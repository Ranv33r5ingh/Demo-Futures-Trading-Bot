from bot.client import BinanceClient
from bot.logging_config import setup_logger

logger = setup_logger("trading_bot.orders")

ORDER_ENDPOINT      = "/fapi/v1/order"
ALGO_ORDER_ENDPOINT = "/fapi/v1/algoOrder"


def place_market_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    quantity: float,
) -> dict:
    """
    Place a MARKET order on Binance Futures Demo (USDT-M).
    Endpoint: POST /fapi/v1/order
    """
    params = {
        "symbol":   symbol,
        "side":     side,
        "type":     "MARKET",
        "quantity": quantity,
    }
    logger.info(
        "Placing MARKET order | symbol=%s side=%s qty=%s",
        symbol, side, quantity,
    )
    response = client.post(ORDER_ENDPOINT, params)
    logger.info(
        "MARKET order response | orderId=%s status=%s",
        response.get("orderId"), response.get("status"),
    )
    return response


def place_limit_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    quantity: float,
    price: float,
    time_in_force: str = "GTC",
) -> dict:
    """
    Place a LIMIT order on Binance Futures Demo (USDT-M).
    Endpoint: POST /fapi/v1/order
    """
    params = {
        "symbol":      symbol,
        "side":        side,
        "type":        "LIMIT",
        "quantity":    quantity,
        "price":       price,
        "timeInForce": time_in_force,
    }
    logger.info(
        "Placing LIMIT order | symbol=%s side=%s qty=%s price=%s tif=%s",
        symbol, side, quantity, price, time_in_force,
    )
    response = client.post(ORDER_ENDPOINT, params)
    logger.info(
        "LIMIT order response | orderId=%s status=%s",
        response.get("orderId"), response.get("status"),
    )
    return response


def place_stop_limit_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    quantity: float,
    price: float,
    stop_price: float,
    time_in_force: str = "GTC",
) -> dict:
    """
    Place a STOP (Stop-Limit) order on Binance Futures Demo (USDT-M).
    Endpoint: POST /fapi/v1/algoOrder

    As of the Binance API breaking change on 2025-12-09, conditional order
    types (STOP, STOP_MARKET, TAKE_PROFIT, TRAILING_STOP_MARKET) were moved
    from /fapi/v1/order to /fapi/v1/algoOrder. Using /fapi/v1/order for
    these types returns -4120.

    Key parameter differences vs /fapi/v1/order:
      - algoType     : mandatory, only accepts "CONDITIONAL"
      - triggerPrice : replaces stopPrice — this is the trigger/activation price
      - price        : the limit price at which the order executes after trigger
    """
    params = {
        "algoType":     "CONDITIONAL",
        "symbol":       symbol,
        "side":         side,
        "type":         "STOP",
        "quantity":     quantity,
        "price":        price,
        "triggerPrice": stop_price,
        "timeInForce":  time_in_force,
        "workingType":  "CONTRACT_PRICE",
    }
    logger.info(
        "Placing STOP order | symbol=%s side=%s qty=%s price=%s triggerPrice=%s tif=%s",
        symbol, side, quantity, price, stop_price, time_in_force,
    )
    response = client.post(ALGO_ORDER_ENDPOINT, params)
    logger.info(
        "STOP order response | algoId=%s algoStatus=%s",
        response.get("algoId"),
        response.get("algoStatus", response.get("status", "SUBMITTED")),
    )
    return response
