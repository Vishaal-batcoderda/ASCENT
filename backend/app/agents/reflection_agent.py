import json
import logging
from typing import Literal

from openai import BadRequestError
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.prompts.reflection_prompt import REFLECTION_SYSTEM_PROMPT
from app.services.llm_service import LLMGenerationError, llm_service

logger = logging.getLogger(__name__)


class ReflectionAssessment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    overall_quality: Literal[
        "Excellent", "Good", "Fair", "Poor"
    ]

    confidence: int = Field(strict=True, ge=0, le=100)

    summary: str = Field(min_length=1)
    strengths: list[str]
    weaknesses: list[str]
    missing_information: list[str]
    verdict: str = Field(min_length=1)


REFLECTION_RESPONSE_SCHEMA = {
    "name": "reflection_assessment",
    "strict": True,
    "schema": {
        "type": "object",
        "properties": {
            "overall_quality": {
                "type": "string",
                "enum": ["Excellent", "Good", "Fair", "Poor"],
            },
            "confidence": {
                "type": "integer",
            },
            "summary": {
                "type": "string",
            },
            "strengths": {
                "type": "array",
                "items": {"type": "string"},
            },
            "weaknesses": {
                "type": "array",
                "items": {"type": "string"},
            },
            "missing_information": {
                "type": "array",
                "items": {"type": "string"},
            },
            "verdict": {
                "type": "string",
            },
        },
        "required": [
            "overall_quality",
            "confidence",
            "summary",
            "strengths",
            "weaknesses",
            "missing_information",
            "verdict",
        ],
        "additionalProperties": False,
    },
}


def _is_json_validate_failed(exc: BadRequestError) -> bool:
    body = getattr(exc, "body", None)
    if isinstance(body, dict):
        error_info = body.get("error")
        if isinstance(error_info, dict) and error_info.get("code") == "json_validate_failed":
            return True
    return "json_validate_failed" in str(exc)


def _fallback_reflection() -> dict:
    return {
        "overall_quality": "Unknown",
        "confidence": 0,
        "summary": "Reflection could not be generated reliably.",
        "strengths": [],
        "weaknesses": [],
        "missing_information": [],
        "verdict": "Assessment unavailable.",
    }


class ReflectionAgent:

    def review_analysis(
        self,
        stock: dict,
        technical: dict,
        news_summary: str,
        analysis: str,
        risk: dict,
    ):

        prompt = f"""
                Stock Information

                Ticker: {stock["ticker"]}
                Company: {stock["company"]}
                Current Price: {stock["current_price"]}
                Currency/quotation unit: {stock.get("currency") or "not recorded; do not assume a currency"}

                Technical Indicators
                Price-based indicators use the same currency/quotation unit above.

                SMA: {technical["sma"]:.2f}
                EMA: {technical["ema"]:.2f}
                RSI: {technical["rsi"]:.2f}
                MACD: {technical["macd"]:.2f}
                
                Bollinger Bands

                Upper Band: {technical["bollinger"]["upper"]:.2f}
                Middle Band: {technical["bollinger"]["middle"]:.2f}
                Lower Band: {technical["bollinger"]["lower"]:.2f}

                News Summary

                {news_summary}

                Analysis

                {analysis}

                Risk Assessment

                {json.dumps(risk, indent=2)}
                """

        try:
            response = llm_service.chat(
                prompt,
                REFLECTION_SYSTEM_PROMPT,
                max_tokens=2500,
                json_schema=REFLECTION_RESPONSE_SCHEMA,
            )
            parsed = json.loads(response)
            validated = ReflectionAssessment.model_validate(parsed)
            return validated.model_dump()
        except BadRequestError as exc:
            if not _is_json_validate_failed(exc):
                raise
            logger.warning(
                "ReflectionAgent Groq json_validate_failed; returning fallback assessment."
            )
            return _fallback_reflection()
        except (LLMGenerationError, json.JSONDecodeError, ValidationError) as exc:
            logger.warning(
                "ReflectionAgent failed (%s); returning fallback assessment.",
                type(exc).__name__,
            )
            return _fallback_reflection()


reflection_agent = ReflectionAgent()
