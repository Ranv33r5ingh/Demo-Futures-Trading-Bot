import re
from typing import Optional

# Supported enums
VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP"}

# Symbol precision map: symbol → (qty_step, price_tick)
# Extend this dict as you add more symbols.
SYMBOL_PRECISION: dict[str, dict] = {
    "BTCUSDT":  {"qty_precision": 3, "price_precision": 1, "min_qty": 0.001},
    "ETHUSDT":  {"qty_precision": 3, "price_precision": 2, "min_qty": 0.001},
    "BNBUSDT":  {"qty_precision": 2, "price_precision": 3, "min_qty": 0.01},
    "SOLUSDT":  {"qty_precision": 0, "price_precision": 3, "min_qty": 1.0},
    "XRPUSDT":  {"qty_precision": 1, "price_precision": 4, "min_qty": 1.0},
}


class ValidationError(ValueError):
    """Raised when user-provided CLI input fails validation."""
    pass


def validate_symbol(symbol: str) -> str:
    symbol = symbol.upper().strip()
    if not re.fullmatch(r"[A-Z]{2,20}", symbol):
        raise ValidationError(
            f"Invalid symbol '{symbol}'. Expected uppercase letters only (e.g., BTCUSDT)."
        )
    return symbol


def validate_side(side: str) -> str:
    side = side.upper().strip()
    if side not in VALID_SIDES:
        raise ValidationError(
            f"Invalid side '{side}'. Must be one of: {', '.join(VALID_SIDES)}."
        )
    return side


def validate_order_type(order_type: str) -> str:
    order_type = order_type.upper().strip()
    if order_type not in VALID_ORDER_TYPES:
        raise ValidationError(
            f"Invalid order type '{order_type}'. Must be one of: {', '.join(VALID_ORDER_TYPES)}."
        )
    return order_type


def validate_quantity(quantity: str, symbol: Optional[str] = None) -> float:
    try:
        qty = float(quantity)
    except (TypeError, ValueError):
        raise ValidationError(f"Invalid quantity '{quantity}'. Must be a positive number.")

    if qty <= 0:
        raise ValidationError(f"Quantity must be greater than 0. Got: {qty}")

    if symbol and symbol in SYMBOL_PRECISION:
        precision_info = SYMBOL_PRECISION[symbol]
        min_qty = precision_info["min_qty"]
        qty_precision = precision_info["qty_precision"]

        if qty < min_qty:
            raise ValidationError(
                f"Quantity {qty} is below minimum {min_qty} for {symbol}."
            )
        # Round to allowed precision
        qty = round(qty, qty_precision)

    return qty


def validate_price(price: str, symbol: Optional[str] = None) -> float:
    try:
        p = float(price)
    except (TypeError, ValueError):
        raise ValidationError(f"Invalid price '{price}'. Must be a positive number.")

    if p <= 0:
        raise ValidationError(f"Price must be greater than 0. Got: {p}")

    if symbol and symbol in SYMBOL_PRECISION:
        price_precision = SYMBOL_PRECISION[symbol]["price_precision"]
        p = round(p, price_precision)

    return p


def validate_inputs(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: Optional[str] = None,
    stop_price: Optional[str] = None,
) -> dict:
    """
    Master validator. Returns a clean dict of validated values.
    Raises ValidationError on any failure.
    """
    v_symbol = validate_symbol(symbol)
    v_side = validate_side(side)
    v_type = validate_order_type(order_type)
    v_qty = validate_quantity(quantity, symbol=v_symbol)

    result = {
        "symbol": v_symbol,
        "side": v_side,
        "order_type": v_type,
        "quantity": v_qty,
        "price": None,
        "stop_price": None,
    }

    if v_type in ("LIMIT", "STOP"):
        if price is None:
            raise ValidationError(
                f"--price is required for {v_type} orders."
            )
        result["price"] = validate_price(price, symbol=v_symbol)

    if v_type == "STOP":
        if stop_price is None:
            raise ValidationError(
                "--stop-price is required for STOP orders."
            )
        result["stop_price"] = validate_price(stop_price, symbol=v_symbol)

        # Logical check: stop_price should be above price for sell-stop,
        # below price for buy-stop — warn but don't block.
        sp = result["stop_price"]
        lp = result["price"]
        if v_side == "SELL" and sp <= lp:
            raise ValidationError(
                f"For a SELL STOP order, stop_price ({sp}) must be greater than price ({lp})."
            )
        if v_side == "BUY" and sp >= lp:
            raise ValidationError(
                f"For a BUY STOP order, stop_price ({sp}) must be less than price ({lp})."
            )

    return result