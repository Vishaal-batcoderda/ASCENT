import json
from typing import Literal
from pydantic import BaseModel, Field, ValidationError

from app.services.llm_service import llm_service
from app.prompts.risk_prompt import RISK_SYSTEM_PROMPT

RiskLevel = Literal["Low", "Medium", "High"]


class RiskDimensions(BaseModel):
    technical: RiskLevel
    market: RiskLevel
    news: RiskLevel
    analysis: RiskLevel


class RiskAssessment(BaseModel):
    level: RiskLevel
    confidence: int = Field(strict=True, ge=0, le=100)
    dimensions: RiskDimensions
    summary: str = Field(min_length=1)
    factors: list[str]

class RiskAgent:

    def assess_risk(
        self,
        stock: dict,
        technical: dict,
        news_summary: str,
        analysis: str,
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

                Preliminary Analysis

                {analysis}
                """

        response = llm_service.chat(
            prompt,
            RISK_SYSTEM_PROMPT,
            json_mode=True,
        )

        try:
            parsed = json.loads(response)

            validated = RiskAssessment(**parsed)

            return validated.dict()

        except (ValueError, TypeError, ValidationError) as exc:
            print(
                f"RiskAgent returned an invalid assessment: "
                f"{type(exc).__name__}"
            )

            return {
                "level": "Unknown",
                "confidence": 0,
                "dimensions": {
                    "technical": "Unknown",
                    "market": "Unknown",
                    "news": "Unknown",
                    "analysis": "Unknown",
                },
                "summary": (
                    "The risk assessment could not be generated "
                    "reliably from the available information."
                ),
                "factors": [],
            }


risk_agent = RiskAgent()