import json
from typing import Literal

from pydantic import BaseModel, Field, ConfigDict, ValidationError
from app.services.llm_service import llm_service
from app.prompts.reflection_prompt import REFLECTION_SYSTEM_PROMPT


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

                Technical Indicators

                SMA: {technical["sma"]:.2f}
                EMA: {technical["ema"]:.2f}
                RSI: {technical["rsi"]:.2f}
                MACD: {technical["macd"]:.2f}
                
                Bollinger Bands:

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

        response = llm_service.chat(
            prompt,
            REFLECTION_SYSTEM_PROMPT,
            json_mode=True
        )

        try:
            parsed = json.loads(response)

            validated = ReflectionAssessment.model_validate(parsed)

            return validated.model_dump()

        except (ValueError, TypeError) as exc:
            print(
                "ReflectionAgent returned invalid data: "
                f"{type(exc).__name__}"
            )

            return {
                "overall_quality": "Unknown",
                "confidence": 0,
                "summary": (
                    "Reflection could not be generated reliably."
                ),
                "strengths": [],
                "weaknesses": [],
                "missing_information": [],
                "verdict": "Assessment unavailable."
            }


reflection_agent = ReflectionAgent()