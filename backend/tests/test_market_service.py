import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd
from fastapi import HTTPException

from app.schemas.responses import AnalysisResponse, StockInfoResponse
from app.api.stock import format_analysis_response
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

    @patch("app.services.market_service.yf.Ticker")
    def test_extracts_supported_currencies_without_extra_provider_requests(self, mock_ticker):
        stock = mock_ticker.return_value
        stock.info = {
            "currentPrice": 1450.25,
            "currency": "inr",
            "marketCapCurrency": "INR",
            "longName": "Reliance Industries Limited",
        }

        result = market_service.get_stock_info("RELIANCE.NS")
        serialized = AnalysisResponse(market=result).model_dump()

        self.assertEqual(result["currency"], "INR")
        self.assertEqual(result["market_cap_currency"], "INR")
        self.assertEqual(
            StockInfoResponse.model_validate(result).currency,
            "INR",
        )
        self.assertEqual(serialized["market"]["currency"], "INR")
        self.assertEqual(serialized["market"]["market_cap_currency"], "INR")
        research_result = format_analysis_response(
            {
                "market": {
                    "stock": result,
                    "history": pd.DataFrame(
                        {"Close": [1450.25]},
                        index=pd.DatetimeIndex(
                            ["2026-12-17"],
                            name="Date",
                        ),
                    ),
                }
            },
            research_id="research-id",
        )
        self.assertEqual(research_result["market"]["currency"], "INR")
        self.assertEqual(mock_ticker.call_count, 1)
        stock.history.assert_not_called()

    @patch("app.services.market_service.yf.Ticker")
    def test_market_cap_currency_requires_explicit_provider_metadata(self, mock_ticker):
        stock = mock_ticker.return_value
        stock.info = {
            "currentPrice": 123.45,
            "currency": "GBp",
            "marketCap": 1_000_000,
        }

        result = market_service.get_stock_info("TEST.L")

        self.assertEqual(result["currency"], "GBp")
        self.assertIsNone(result["market_cap_currency"])

    @patch("app.services.market_service.yf.Ticker")
    def test_currency_validation_preserves_pence_and_rejects_missing_or_invalid(self, mock_ticker):
        stock = mock_ticker.return_value
        for supplied, expected in (
            ("USD", "USD"),
            ("EUR", "EUR"),
            ("GBp", "GBp"),
            ("GBX", "GBX"),
            ("", None),
            ("US D", None),
            ("ZZZ", None),
            (None, None),
        ):
            stock.info = {"currentPrice": 12.5, "currency": supplied}
            result = market_service.get_stock_info("TEST")
            self.assertEqual(result["currency"], expected)

        legacy = {
            "ticker": "OLD",
            "company": "Old Company",
            "current_price": 1.0,
            "market_cap": None,
            "volume": None,
            "high_52_week": None,
            "low_52_week": None,
        }
        self.assertIsNone(StockInfoResponse.model_validate(legacy).currency)


if __name__ == "__main__":
    unittest.main()