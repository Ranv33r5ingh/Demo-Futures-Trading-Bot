#!/usr/bin/env python3
"""
cli.py — Entry point for the Binance Futures Demo Trading Bot.

Usage examples:
  python cli.py --symbol BTCUSDT --side BUY  --type MARKET --quantity 0.01
  python cli.py --symbol BTCUSDT --side SELL --type LIMIT  --quantity 0.01 --price 99000
  python cli.py --symbol BTCUSDT --side SELL --type STOP   --quantity 0.01 --price 83000 --stop-price 84000
"""

import argparse
import os
import sys

from dotenv import load_dotenv

from bot.logging_config import setup_logger
from bot.validators import ValidationError, validate_inputs
from bot.client import BinanceClient
from bot.orders import place_market_order, place_limit_order, place_stop_limit_order

load_dotenv()

logger = setup_logger("trading_bot.cli")


# ──────────────────────────────────────────────
# Output helpers
# ──────────────────────────────────────────────

def print_request_summary(params: dict) -> None:
    print("\n========== ORDER REQUEST ==========")
    print(f"  Symbol     : {params['symbol']}")
    print(f"  Side       : {params['side']}")
    print(f"  Type       : {params['order_type']}")
    print(f"  Quantity   : {params['quantity']}")
    if params.get("price") is not None:
        print(f"  Price      : {params['price']}")
    if params.get("stop_price") is not None:
        print(f"  Stop Price : {params['stop_price']}")
    print("====================================\n")


def print_order_response(response: dict) -> None:
    print("========== ORDER RESPONSE ==========")
    order_id = response.get("orderId") or response.get("algoId", "N/A")
    print(f"  Order ID     : {order_id}")
    print(f"  Client ID    : {response.get('clientOrderId') or response.get('clientAlgoId', 'N/A')}")
    status = response.get("status") or response.get("algoStatus", "SUBMITTED")
    print(f"  Status       : {status}")
    print(f"  Executed Qty : {response.get('executedQty', 'N/A')}")
    avg_price = response.get("avgPrice") or response.get("price", "N/A")
    print(f"  Avg Price    : {avg_price}")
    print(f"  Time in Force: {response.get('timeInForce', 'N/A')}")
    created = response.get("updateTime") or response.get("createTime", "N/A")
    print(f"  Created At   : {created}")
    print("====================================\n")



# ──────────────────────────────────────────────
# Argument parser
# ──────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Place orders on Binance Futures Demo (USDT-M)",
        formatter_class=argparse.RawTextHelpFormatter,
        epilog="""
Examples:
  python cli.py --symbol BTCUSDT --side BUY  --type MARKET --quantity 0.01
  python cli.py --symbol BTCUSDT --side SELL --type LIMIT  --quantity 0.01 --price 99000
  python cli.py --symbol BTCUSDT --side SELL --type STOP   --quantity 0.01 --price 83000 --stop-price 84000
        """,
    )
    parser.add_argument(
        "--symbol",
        required=True,
        help="Trading pair symbol (e.g., BTCUSDT)",
    )
    parser.add_argument(
        "--side",
        required=True,
        help="Order side: BUY or SELL",
    )
    parser.add_argument(
        "--type",
        required=True,
        dest="order_type",
        help="Order type: MARKET | LIMIT | STOP",
    )
    parser.add_argument(
        "--quantity",
        required=True,
        help="Order quantity (e.g., 0.01)",
    )
    parser.add_argument(
        "--price",
        required=False,
        default=None,
        help="Limit price — required for LIMIT and STOP orders",
    )
    parser.add_argument(
        "--stop-price",
        required=False,
        default=None,
        dest="stop_price",
        help="Trigger price — required for STOP orders",
    )
    return parser


# ──────────────────────────────────────────────
# Main
# ──────────────────────────────────────────────

def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    logger.debug(
        "CLI args received | symbol=%s side=%s type=%s qty=%s price=%s stop_price=%s",
        args.symbol, args.side, args.order_type,
        args.quantity, args.price, args.stop_price,
    )

    # ── 1. Load credentials ──────────────────────────────────────────
    api_key    = os.getenv("BINANCE_API_KEY", "").strip()
    api_secret = os.getenv("BINANCE_API_SECRET", "").strip()

    if not api_key or not api_secret:
        logger.error("Missing API credentials in .env")
        print("❌ Error: API credentials not found. Set BINANCE_API_KEY and BINANCE_API_SECRET in .env")
        sys.exit(1)

    # ── 2. Validate inputs ───────────────────────────────────────────
    try:
        validated = validate_inputs(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
        )
    except ValidationError as exc:
        logger.warning("Validation failed: %s", exc)
        print(f"❌ Validation Error: {exc}")
        sys.exit(1)

    # ── 3. Print request summary ─────────────────────────────────────
    print_request_summary(validated)

    # ── 4. Initialise client ─────────────────────────────────────────
    try:
        client = BinanceClient(api_key=api_key, api_secret=api_secret)
    except ValueError as exc:
        logger.error("Client init failed: %s", exc)
        print(f"❌ Client Error: {exc}")
        sys.exit(1)

    # ── 5. Place order ───────────────────────────────────────────────
    try:
        order_type = validated["order_type"]

        if order_type == "MARKET":
            response = place_market_order(
                client=client,
                symbol=validated["symbol"],
                side=validated["side"],
                quantity=validated["quantity"],
            )
        elif order_type == "LIMIT":
            response = place_limit_order(
                client=client,
                symbol=validated["symbol"],
                side=validated["side"],
                quantity=validated["quantity"],
                price=validated["price"],
            )
        elif order_type == "STOP":
            response = place_stop_limit_order(
                client=client,
                symbol=validated["symbol"],
                side=validated["side"],
                quantity=validated["quantity"],
                price=validated["price"],
                stop_price=validated["stop_price"],
            )
        else:
            raise RuntimeError(f"Unhandled order type: {order_type}")

    except RuntimeError as exc:
        logger.error("Order placement failed: %s", exc, exc_info=True)
        print(f"❌ Order Failed: {exc}")
        sys.exit(1)

    # ── 6. Print response and confirm ────────────────────────────────
    print_order_response(response)
    print("✅ Order placed successfully!")
    logger.info(
        "Order placed successfully | orderId=%s",
        response.get("orderId") or response.get("algoId"),
    )


if __name__ == "__main__":
    main()
