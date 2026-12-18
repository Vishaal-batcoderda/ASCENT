import math
import numbers

import numpy as np
import pandas as pd
import yfinance as yf
from fastapi import HTTPException

from app.core.currency import normalize_currency

REQUIRED_OHLCV_COLUMNS = ["Open", "High", "Low", "Close", "Volume"]
PRICE_FALLBACK_KEYS = ("currentPrice", "regularMarketPrice", "previousClose")


class MarketService:
    def _normalize_ticker(self, ticker: str) -> str:
        normalized = (ticker or "").strip().upper()
        if not normalized:
            raise HTTPException(
                status_code=400,
                detail="Ticker symbol cannot be empty.",
            )
        return normalized

    def _is_valid_positive_number(self, value) -> bool:
        if isinstance(value, bool):
            return False
        if not isinstance(value, numbers.Real):
            return False
        numeric = float(value)
        return math.isfinite(numeric) and numeric > 0

    def _sanitize_optional_number(self, value, as_int: bool = False):
        if isinstance(value, bool) or not isinstance(value, numbers.Real):
            return None
        numeric = float(value)
        if not math.isfinite(numeric):
            return None
        return int(numeric) if as_int else numeric

    def _extract_price(self, info: dict) -> tuple[float, str] | tuple[None, None]:
        for key in PRICE_FALLBACK_KEYS:
            value = info.get(key)
            if self._is_valid_positive_number(value):
                return float(value), key
        return None, None

    def _extract_company_name(self, info: dict, ticker: str) -> str:
        for key in ("longName", "shortName"):
            value = info.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
        return ticker

    def _validate_stock(self, info: dict, ticker: str) -> tuple[float, str]:
        if not isinstance(info, dict) or not info:
            raise HTTPException(
                status_code=404,
                detail=f"Ticker '{ticker}' not found.",
            )

        price, price_source = self._extract_price(info)
        if price is None or price_source is None:
            raise HTTPException(
                status_code=404,
                detail=f"Ticker '{ticker}' not found or has no valid market price data.",
            )
        return price, price_source

    def get_stock_info(self, ticker: str):
        normalized_ticker = self._normalize_ticker(ticker)

        try:
            stock = yf.Ticker(normalized_ticker)
            info = stock.info
        except Exception as exc:
            raise HTTPException(
                status_code=503,
                detail=f"Market data provider error while fetching '{normalized_ticker}'.",
            ) from exc

        price, price_source = self._validate_stock(info, normalized_ticker)

        return {
            "ticker": normalized_ticker,
            "company": self._extract_company_name(info, normalized_ticker),
            "current_price": price,
            "price_source": price_source,
            "currency": normalize_currency(info.get("currency")),
            "market_cap": self._sanitize_optional_number(info.get("marketCap"), as_int=True),
            "market_cap_currency": normalize_currency(
                info.get("marketCapCurrency")
            ),
            "volume": self._sanitize_optional_number(info.get("volume"), as_int=True),
            "high_52_week": self._sanitize_optional_number(info.get("fiftyTwoWeekHigh")),
            "low_52_week": self._sanitize_optional_number(info.get("fiftyTwoWeekLow")),
        }

    def get_historical_data(self, ticker: str, period: str = "6mo"):
        normalized_ticker = self._normalize_ticker(ticker)

        try:
            stock = yf.Ticker(normalized_ticker)
            history = stock.history(period=period)
        except Exception as exc:
            raise HTTPException(
                status_code=503,
                detail=f"Market data provider error while fetching historical data for '{normalized_ticker}'.",
            ) from exc

        if not isinstance(history, pd.DataFrame):
            raise HTTPException(
                status_code=502,
                detail=f"Invalid historical data payload received for '{normalized_ticker}'.",
            )

        if history.empty:
            raise HTTPException(
                status_code=404,
                detail=f"No historical data found for '{normalized_ticker}'.",
            )

        missing_columns = [
            col for col in REQUIRED_OHLCV_COLUMNS if col not in history.columns
        ]
        if missing_columns:
            raise HTTPException(
                status_code=502,
                detail=(
                    f"Incomplete historical data for '{normalized_ticker}': "
                    f"missing required columns {', '.join(missing_columns)}."
                ),
            )

        ohlcv = history[REQUIRED_OHLCV_COLUMNS].copy()

        # Remove provider rows containing no usable price data.
        ohlcv = ohlcv.dropna(
            subset=["Open", "High", "Low", "Close"],
            how="all",
        )

        if ohlcv.empty:
            raise HTTPException(
                status_code=502,
                detail=f"No usable historical price data received for '{normalized_ticker}'.",
            )

        close_series = ohlcv["Close"]

        if close_series.dtype == bool or close_series.map(lambda v: isinstance(v, bool)).any():
            raise HTTPException(
                status_code=502,
                detail=f"Invalid closing price data received for '{normalized_ticker}'.",
            )

        numeric_close = pd.to_numeric(close_series, errors="coerce")
        invalid_close = (
            numeric_close.isna()
            | ~np.isfinite(numeric_close.to_numpy(dtype=float, na_value=np.nan))
            | (numeric_close <= 0)
        )
        if invalid_close.any():
            raise HTTPException(
                status_code=502,
                detail=(
                    f"Malformed closing price data received for '{normalized_ticker}': "
                    "contains missing, non-finite, or non-positive values."
                ),
            )

        return ohlcv


market_service = MarketService()