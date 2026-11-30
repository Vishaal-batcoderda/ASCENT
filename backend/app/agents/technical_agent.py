import math
import numbers

import numpy as np
import pandas as pd
from fastapi import HTTPException

from app.services.technical_service import technical_service


class TechnicalAgent:

    def _latest_indicator(self, indicator, name: str) -> float:
        if not isinstance(indicator, pd.Series) or indicator.empty:
            raise HTTPException(
                status_code=422,
                detail=f"Missing or empty data for technical indicator '{name}'.",
            )

        latest = indicator.iloc[-1]
        if latest is None or isinstance(latest, (bool, np.bool_)) or pd.isna(latest):
            raise HTTPException(
                status_code=422,
                detail=f"Missing or stale final value for technical indicator '{name}'.",
            )

        if not isinstance(latest, numbers.Real):
            raise HTTPException(
                status_code=422,
                detail=f"Invalid non-numeric final value for technical indicator '{name}'.",
            )

        numeric = float(latest)
        if not math.isfinite(numeric):
            raise HTTPException(
                status_code=422,
                detail=f"Non-finite final value computed for technical indicator '{name}'.",
            )

        return round(numeric, 2)

    def analyze(
        self,
        history,
        sma_window: int = 20,
        ema_window: int = 20,
        rsi_window: int = 14,
        macd_fast: int = 12,
        macd_slow: int = 26,
        bollinger_window: int = 20,
    ):

        sma = technical_service.calculate_sma(history, sma_window)
        ema = technical_service.calculate_ema(history, ema_window)
        rsi = technical_service.calculate_rsi(history, rsi_window)
        macd = technical_service.calculate_macd(history, macd_fast, macd_slow)

        bollinger = technical_service.calculate_bollinger_bands(
            history,
            bollinger_window,
        )

        return {
            "sma": self._latest_indicator(sma, "SMA"),
            "ema": self._latest_indicator(ema, "EMA"),
            "rsi": self._latest_indicator(rsi, "RSI"),
            "macd": self._latest_indicator(macd, "MACD"),
            "bollinger": {
                "upper": self._latest_indicator(bollinger["upper"], "Bollinger Upper Band"),
                "middle": self._latest_indicator(bollinger["middle"], "Bollinger Middle Band"),
                "lower": self._latest_indicator(bollinger["lower"], "Bollinger Lower Band"),
            },
        }


technical_agent = TechnicalAgent()