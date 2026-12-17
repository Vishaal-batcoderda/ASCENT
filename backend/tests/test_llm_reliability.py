import json
import os
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import httpx
from openai import (
    APIConnectionError,
    AuthenticationError,
    BadRequestError,
    InternalServerError,
    RateLimitError,
)

# Allow importing LLMService in CI environments without real API credentials.
os.environ.setdefault("GROQ_API_KEY", "test-placeholder-key")

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.agents.news_agent import news_agent  # noqa: E402
from app.agents.planner_agent import planner_agent  # noqa: E402
from app.agents.reflection_agent import (  # noqa: E402
    REFLECTION_RESPONSE_SCHEMA,
    reflection_agent,
)
from app.agents.report_agent import report_agent  # noqa: E402
from app.services.llm_service import (  # noqa: E402
    LLMEmptyResponseError,
    LLMGenerationError,
    LLMService,
    LLMTruncatedError,
)

STOCK_FIXTURE = {
    "ticker": "AAPL",
    "company": "Apple Inc.",
    "current_price": 190.0,
}
TECH_FIXTURE = {
    "sma": 185.0,
    "ema": 186.0,
    "rsi": 55.0,
    "macd": 1.2,
    "bollinger": {"upper": 195.0, "middle": 185.0, "lower": 175.0},
}
RISK_FIXTURE = {
    "level": "Medium",
    "confidence": 80,
    "summary": "Moderate risk.",
    "factors": ["Valuation"],
}


def _make_request() -> httpx.Request:
    return httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")


def _make_response(status_code: int, body: dict) -> httpx.Response:
    return httpx.Response(status_code=status_code, json=body, request=_make_request())


class TestLLMService(unittest.TestCase):
    def test_sdk_retries_are_disabled_to_avoid_provider_rate_limit_storms(self):
        with patch("app.services.llm_service.OpenAI") as openai_client:
            LLMService()

        self.assertEqual(openai_client.call_args.kwargs["max_retries"], 0)

    def test_reasoning_effort_forwarding_and_backward_compatibility(self):
        svc = LLMService()
        mock_create = MagicMock(
            return_value=SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        finish_reason="stop",
                        message=SimpleNamespace(content="ok"),
                    )
                ]
            )
        )
        svc.client = SimpleNamespace(
            chat=SimpleNamespace(completions=SimpleNamespace(create=mock_create))
        )

        self.assertEqual(svc.chat("prompt"), "ok")
        kwargs = mock_create.call_args.kwargs
        self.assertNotIn("reasoning_effort", kwargs)
        self.assertNotIn("response_format", kwargs)
        self.assertEqual(kwargs["max_tokens"], 1000)

        svc.chat("prompt", json_mode=True, reasoning_effort="low")
        kwargs = mock_create.call_args.kwargs
        self.assertEqual(kwargs["reasoning_effort"], "low")
        self.assertEqual(kwargs["response_format"], {"type": "json_object"})

        svc.chat("prompt", json_mode=True, json_schema=REFLECTION_RESPONSE_SCHEMA)
        kwargs = mock_create.call_args.kwargs
        self.assertNotIn("reasoning_effort", kwargs)
        self.assertEqual(
            kwargs["response_format"],
            {
                "type": "json_schema",
                "json_schema": REFLECTION_RESPONSE_SCHEMA,
            },
        )

    def test_truncation_and_empty_response_errors(self):
        svc = LLMService()

        svc.client = SimpleNamespace(
            chat=SimpleNamespace(
                completions=SimpleNamespace(
                    create=MagicMock(
                        return_value=SimpleNamespace(
                            choices=[
                                SimpleNamespace(
                                    finish_reason="length",
                                    message=SimpleNamespace(content="partial"),
                                )
                            ]
                        )
                    )
                )
            )
        )
        with self.assertRaises(LLMTruncatedError) as ctx:
            svc.chat("p")
        self.assertIsInstance(ctx.exception, LLMGenerationError)
        self.assertIsInstance(ctx.exception, RuntimeError)

        svc.client = SimpleNamespace(
            chat=SimpleNamespace(
                completions=SimpleNamespace(
                    create=MagicMock(return_value=SimpleNamespace(choices=[]))
                )
            )
        )
        with self.assertRaises(LLMEmptyResponseError) as ctx_empty:
            svc.chat("p")
        self.assertIsInstance(ctx_empty.exception, LLMGenerationError)
        self.assertIsInstance(ctx_empty.exception, RuntimeError)

        svc.client = SimpleNamespace(
            chat=SimpleNamespace(
                completions=SimpleNamespace(
                    create=MagicMock(
                        return_value=SimpleNamespace(
                            choices=[
                                SimpleNamespace(
                                    finish_reason="stop",
                                    message=SimpleNamespace(content="   "),
                                )
                            ]
                        )
                    )
                )
            )
        )
        with self.assertRaises(LLMEmptyResponseError):
            svc.chat("p")


class TestNewsAgent(unittest.TestCase):
    def test_config_and_full_summary_preserved(self):
        long_summary = "S" * 800
        articles = [
            {
                "title": "Headline",
                "summary": long_summary,
                "publisher": "Reuters",
                "published": "2026-12-16",
                "url": "https://example.com",
            }
        ]
        with patch("app.agents.news_agent.news_service.get_news", return_value=articles), patch(
            "app.agents.news_agent.llm_service.chat", return_value="Bullish summary"
        ) as mock_chat:
            out = news_agent.summarize_news("AAPL")

        self.assertEqual(out, "Bullish summary")
        kwargs = mock_chat.call_args.kwargs
        self.assertEqual(kwargs["max_tokens"], 1800)
        self.assertEqual(kwargs["reasoning_effort"], "low")
        self.assertIn(long_summary, mock_chat.call_args.args[0])

    def test_no_news_and_truncation_propagation(self):
        with patch("app.agents.news_agent.news_service.get_news", return_value=[]), patch(
            "app.agents.news_agent.llm_service.chat"
        ) as mock_chat:
            out = news_agent.summarize_news("AAPL")
        self.assertIn("No recent news articles", out)
        self.assertFalse(mock_chat.called)

        articles = [{"title": "T", "summary": "S"}]
        with patch("app.agents.news_agent.news_service.get_news", return_value=articles), patch(
            "app.agents.news_agent.llm_service.chat",
            side_effect=LLMTruncatedError("truncated"),
        ):
            with self.assertRaises(LLMTruncatedError):
                news_agent.summarize_news("AAPL")


class TestReflectionAndReportAgents(unittest.TestCase):
    def test_strict_schema_config_and_valid_parsing(self):
        valid_payload = json.dumps(
            {
                "overall_quality": "Good",
                "confidence": 82,
                "summary": "Coherent analysis.",
                "strengths": ["Clear indicators"],
                "weaknesses": ["Short horizon"],
                "missing_information": ["Guidance"],
                "verdict": "Solid review.",
            }
        )
        with patch(
            "app.agents.reflection_agent.llm_service.chat", return_value=valid_payload
        ) as mock_chat:
            out = reflection_agent.review_analysis(
                STOCK_FIXTURE, TECH_FIXTURE, "News", "Analysis", RISK_FIXTURE
            )

        self.assertEqual(out["overall_quality"], "Good")
        self.assertEqual(out["confidence"], 82)
        kwargs = mock_chat.call_args.kwargs
        self.assertEqual(kwargs["max_tokens"], 2500)
        self.assertEqual(kwargs["json_schema"], REFLECTION_RESPONSE_SCHEMA)
        self.assertNotIn("reasoning_effort", kwargs)

    def test_fallback_on_recoverable_failures_without_raw_logging(self):
        jvf_err = BadRequestError(
            "json_validate_failed",
            response=_make_response(
                400,
                {
                    "error": {
                        "code": "json_validate_failed",
                        "message": "Failed",
                        "failed_generation": "SECRET_RAW_OUTPUT",
                    }
                },
            ),
            body={
                "error": {
                    "code": "json_validate_failed",
                    "message": "Failed",
                    "failed_generation": "SECRET_RAW_OUTPUT",
                }
            },
        )
        recoverable = [
            jvf_err,
            LLMTruncatedError("cut off"),
            LLMEmptyResponseError("empty"),
        ]
        for exc in recoverable:
            with patch("app.agents.reflection_agent.llm_service.chat", side_effect=exc), patch(
                "app.agents.reflection_agent.logger.warning"
            ) as mock_warn:
                out = reflection_agent.review_analysis(
                    STOCK_FIXTURE, TECH_FIXTURE, "News", "Analysis", RISK_FIXTURE
                )
            self.assertEqual(out["overall_quality"], "Unknown")
            self.assertEqual(out["confidence"], 0)
            self.assertTrue(mock_warn.called)
            logged = " ".join(str(a) for a in mock_warn.call_args.args)
            self.assertNotIn("SECRET_RAW_OUTPUT", logged)

        invalid_payloads = [
            "not-json",
            json.dumps(
                {
                    "overall_quality": "Invalid",
                    "confidence": 50,
                    "summary": "x",
                    "strengths": [],
                    "weaknesses": [],
                    "missing_information": [],
                    "verdict": "y",
                }
            ),
        ]
        for raw in invalid_payloads:
            with patch("app.agents.reflection_agent.llm_service.chat", return_value=raw), patch(
                "app.agents.reflection_agent.logger.warning"
            ) as mock_warn:
                out = reflection_agent.review_analysis(
                    STOCK_FIXTURE, TECH_FIXTURE, "News", "Analysis", RISK_FIXTURE
                )
            self.assertEqual(out["overall_quality"], "Unknown")
            self.assertEqual(out["confidence"], 0)
            self.assertTrue(mock_warn.called)

    def test_propagates_unrelated_api_errors(self):
        unrelated_400 = BadRequestError(
            "Invalid model",
            response=_make_response(
                400, {"error": {"code": "invalid_request_error", "message": "Invalid model"}}
            ),
            body={"error": {"code": "invalid_request_error", "message": "Invalid model"}},
        )
        auth_err = AuthenticationError(
            "bad key",
            response=_make_response(401, {"error": {"message": "bad key"}}),
            body=None,
        )
        rate_err = RateLimitError(
            "429",
            response=_make_response(429, {"error": {"message": "429"}}),
            body=None,
        )
        srv_err = InternalServerError(
            "500",
            response=_make_response(500, {"error": {"message": "500"}}),
            body=None,
        )
        conn_err = APIConnectionError(request=_make_request())

        for exc in [unrelated_400, auth_err, rate_err, srv_err, conn_err]:
            with patch("app.agents.reflection_agent.llm_service.chat", side_effect=exc):
                with self.assertRaises(type(exc)):
                    reflection_agent.review_analysis(
                        STOCK_FIXTURE, TECH_FIXTURE, "News", "Analysis", RISK_FIXTURE
                    )

    def test_report_agent_handles_unavailable_and_valid_reflection(self):
        fallback = {
            "overall_quality": "Unknown",
            "confidence": 0,
            "summary": "Reflection could not be generated reliably.",
            "strengths": [],
            "weaknesses": [],
            "missing_information": [],
            "verdict": "Assessment unavailable.",
        }
        with patch(
            "app.agents.report_agent.llm_service.chat", return_value="# Report"
        ) as mock_chat:
            out = report_agent.generate_report(
                STOCK_FIXTURE, TECH_FIXTURE, "News", "Analysis", RISK_FIXTURE, fallback
            )
        self.assertEqual(out, "# Report")
        prompt = mock_chat.call_args.args[0]
        self.assertIn("Reflection Status: Unavailable", prompt)
        self.assertIn("Do NOT present this as a validated quality review", prompt)

        valid_refl = {
            "overall_quality": "Good",
            "confidence": 85,
            "summary": "Solid.",
            "strengths": ["Good data"],
            "weaknesses": [],
            "missing_information": [],
            "verdict": "Approved.",
        }
        with patch(
            "app.agents.report_agent.llm_service.chat", return_value="# Report"
        ) as mock_chat:
            report_agent.generate_report(
                STOCK_FIXTURE, TECH_FIXTURE, "News", "Analysis", RISK_FIXTURE, valid_refl
            )
        prompt = mock_chat.call_args.args[0]
        self.assertIn("Overall Quality: Good", prompt)
        self.assertIn("- Good data", prompt)
        self.assertIn("- None provided.", prompt)


class TestPlannerCompatibility(unittest.TestCase):
    def test_planner_compat(self):
        with patch(
            "app.agents.planner_agent.llm_service.chat",
            return_value='{"agents": ["market", "report"]}',
        ):
            self.assertEqual(
                planner_agent.create_plan("Analyze AAPL"),
                {"agents": ["market", "report"]},
            )


if __name__ == "__main__":
    unittest.main()
