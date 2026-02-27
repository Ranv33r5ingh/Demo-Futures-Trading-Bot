import hashlib
import hmac
import time
import urllib.parse
from typing import Optional

import requests

from bot.logging_config import setup_logger

logger = setup_logger("trading_bot.client")

BASE_URL = "https://demo-fapi.binance.com"


class BinanceClient:
    """
    Low-level REST client for Binance Futures Demo (USDT-M).

    Responsibilities:
      - Construct signed requests using HMAC-SHA256
      - Handle HTTP errors and Binance API error codes
      - Log every request (params) and response (raw JSON)
    """

    def __init__(self, api_key: str, api_secret: str):
        if not api_key or not api_secret:
            raise ValueError("API key and secret must not be empty.")
        self.api_key = api_key.strip()
        self.api_secret = api_secret.strip()
        self.session = requests.Session()
        self.session.headers.update({"X-MBX-APIKEY": self.api_key})
        logger.debug("BinanceClient initialized. Base URL: %s", BASE_URL)

    # ------------------------------------------------------------------
    # Signing
    # ------------------------------------------------------------------

    def _sign(self, query_string: str) -> str:
        """Sign an already-encoded query string with HMAC-SHA256."""
        return hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

    def _build_signed_query(self, params: dict) -> str:
        """
        Encode params → append timestamp + recvWindow → sign the full
        string → append signature at the end.
        Signature is computed BEFORE it is appended, preserving integrity.
        """
        params["timestamp"] = int(time.time() * 1000)
        params["recvWindow"] = 10000
        query_string = urllib.parse.urlencode(params)
        signature = self._sign(query_string)
        return query_string + "&signature=" + signature

    # ------------------------------------------------------------------
    # Response handling
    # ------------------------------------------------------------------

    def _handle_response(self, response: requests.Response) -> dict:
        """
        Parse and return JSON response.
        Raises RuntimeError on HTTP errors or Binance API error codes.

        Success codes:
          - No 'code' key         → standard order endpoint success
          - code == 0             → algoOrder endpoint success
          - code == 200           → legacy success format
        """
        logger.debug(
            "Response [%s] from %s → %s",
            response.status_code,
            response.url,
            response.text,
        )
        try:
            data = response.json()
        except ValueError:
            raise RuntimeError(
                f"Non-JSON response (HTTP {response.status_code}): {response.text}"
            )

        # code: 0 = algoOrder success, 200 = legacy success, absent = standard success
        if isinstance(data, dict) and "code" in data and data["code"] not in (0, 200):
            raise RuntimeError(
                f"Binance API error {data['code']}: {data.get('msg', 'No message')}"
            )

        response.raise_for_status()
        return data

    # ------------------------------------------------------------------
    # HTTP methods
    # ------------------------------------------------------------------

    def post(self, endpoint: str, params: Optional[dict] = None) -> dict:
        """Signed POST request. Sends body as URL-encoded string."""
        params = params or {}
        log_params = {k: v for k, v in params.items()}
        logger.debug("POST %s | params: %s", endpoint, log_params)

        signed_body = self._build_signed_query(params)
        url = BASE_URL + endpoint

        try:
            response = self.session.post(
                url,
                data=signed_body,
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                timeout=10,
            )
        except requests.exceptions.ConnectionError as exc:
            logger.error("Network connection error: %s", exc)
            raise RuntimeError(f"Network connection error: {exc}") from exc
        except requests.exceptions.Timeout as exc:
            logger.error("Request timed out: %s", exc)
            raise RuntimeError(f"Request timed out after 10s: {exc}") from exc

        return self._handle_response(response)

    def get(self, endpoint: str, params: Optional[dict] = None) -> dict:
        """Signed GET request."""
        params = params or {}
        logger.debug("GET %s | params: %s", endpoint, params)

        signed_query = self._build_signed_query(params)
        url = BASE_URL + endpoint + "?" + signed_query

        try:
            response = self.session.get(url, timeout=10)
        except requests.exceptions.ConnectionError as exc:
            logger.error("Network connection error: %s", exc)
            raise RuntimeError(f"Network connection error: {exc}") from exc
        except requests.exceptions.Timeout as exc:
            logger.error("Request timed out: %s", exc)
            raise RuntimeError(f"Request timed out after 10s: {exc}") from exc

        return self._handle_response(response)
