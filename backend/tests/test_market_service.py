import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd
from fastapi import HTTPException

from app.services.market_service import market_service


class TestMarketService(unittest.TestCase):

    def make_history(self, rows):
        return pd.DataFrame(
            rows,
            columns=["Open", "High", "Low", "Close", "Volume"],
        )

    @patch("app.services.market_service.yf.Ticker")
    def test_removes_all_missing_ohlc_rows(self, mock_ticker):
        history = self.make_history([
            [100, 110, 95, 105, 1000],
            [np.nan, np.nan, np.nan, np.nan, 2000],
            [105, 115, 100, 110, 3000],
        ])

        mock_ticker.return_value.history.return_value = history

        result = market_service.get_historical_data("AAPL")

        self.assertEqual(len(result), 2)
        self.assertEqual(result["Close"].tolist(), [105, 110])

    @patch("app.services.market_service.yf.Ticker")
    def test_rejects_partial_missing_close(self, mock_ticker):
        history = self.make_history([
            [100, 110, 95, np.nan, 1000],
        ])

        mock_ticker.return_value.history.return_value = history

        with self.assertRaises(HTTPException) as context:
            market_service.get_historical_data("AAPL")

        self.assertEqual(context.exception.status_code, 502)

    @patch("app.services.market_service.yf.Ticker")
    def test_rejects_all_unusable_rows(self, mock_ticker):
        history = self.make_history([
            [np.nan, np.nan, np.nan, np.nan, 1000],
        ])

        mock_ticker.return_value.history.return_value = history

        with self.assertRaises(HTTPException) as context:
            market_service.get_historical_data("AAPL")

        self.assertEqual(context.exception.status_code, 502)

    @patch("app.services.market_service.yf.Ticker")
    def test_preserves_valid_history(self, mock_ticker):
        history = self.make_history([
            [100, 110, 95, 105, 1000],
            [105, 115, 100, 110, 2000],
        ])

        mock_ticker.return_value.history.return_value = history

        result = market_service.get_historical_data("AAPL")

        pd.testing.assert_frame_equal(result, history)


if __name__ == "__main__":
    unittest.main()