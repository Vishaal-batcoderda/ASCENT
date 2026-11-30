from fastapi import HTTPException
import numpy as np
import pandas as pd


class TechnicalService:
    def _validate_window(self, history: pd.DataFrame, window: int):
        if window <= 0:
            raise HTTPException(
                status_code=400,
                detail=f"Window size ({window}) must be greater than 0."
            )
        if len(history) < window:
            raise HTTPException(
                status_code=400,
                detail=f"Window size ({window}) cannot be greater than available historical data ({len(history)} trading days)."
            )
    def format_indicator(self, indicator: pd.Series):
        indicator = indicator.dropna()
        return [
            {
                "date": str(date.date()),
                "value": round(float(value), 2)
            }
            for date, value in indicator.items()
        ]    
    
    def calculate_sma(self, history: pd.DataFrame, window: int = 20):
        self._validate_window(history, window)
        sma = history["Close"].rolling(window=window).mean()
        return sma
    
    def calculate_ema(self, history: pd.DataFrame, window: int = 20):
        self._validate_window(history, window)

        ema = history["Close"].ewm(
            span=window,
            adjust=False,
            min_periods=window
        ).mean()

        return ema
    
    def calculate_rsi(self, history: pd.DataFrame, window: int = 14):
        if window <= 0:
            raise HTTPException(
                status_code=400,
                detail=f"Window size ({window}) must be greater than 0."
            )
        if len(history) < window + 1:
            raise HTTPException(
                status_code=400,
                detail=f"RSI with window size ({window}) requires at least {window + 1} trading days of historical data (got {len(history)})."
            )

        delta = history["Close"].diff()

        gain = delta.clip(lower=0)
        loss = -delta.clip(upper=0)

        avg_gain = gain.rolling(window=window).mean()
        avg_loss = loss.rolling(window=window).mean()

        rsi = pd.Series(np.nan, index=history.index, dtype=float)
        valid = avg_gain.notna() & avg_loss.notna()

        both_zero = valid & (avg_gain == 0) & (avg_loss == 0)
        zero_loss = valid & (avg_gain > 0) & (avg_loss == 0)
        zero_gain = valid & (avg_gain == 0) & (avg_loss > 0)
        normal = valid & (avg_gain > 0) & (avg_loss > 0)

        rs = avg_gain[normal] / avg_loss[normal]
        rsi.loc[normal] = 100 - (100 / (1 + rs))
        rsi.loc[zero_loss] = 100.0
        rsi.loc[zero_gain] = 0.0
        rsi.loc[both_zero] = 50.0

        return rsi
    
    def calculate_macd(
    self,
    history: pd.DataFrame,
    fast_window: int = 12,
    slow_window: int = 26
    ):

        self._validate_window(history, slow_window)
        fast_ema = self.calculate_ema(history, fast_window)
        slow_ema = self.calculate_ema(history, slow_window)

        macd = fast_ema - slow_ema

        return macd

    def calculate_bollinger_bands(self,history: pd.DataFrame,window: int = 20):

        self._validate_window(history, window)

        sma = self.calculate_sma(history, window)

        std = history["Close"].rolling(window=window).std()

        upper_band = sma + (2 * std)

        lower_band = sma - (2 * std)

        return {
            "upper": upper_band,
            "middle": sma,
            "lower": lower_band
        }
    
technical_service = TechnicalService()