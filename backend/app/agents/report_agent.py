from app.services.llm_service import llm_service
from app.prompts.report_prompt import REPORT_SYSTEM_PROMPT


class ReportAgent:

    def generate_report(
        self,
        stock: dict,
        technical: dict,
        news_summary: str,
        analysis: str,
        risk: dict,
        reflection: dict,
    ):

        reflection_unavailable = (
            not isinstance(reflection, dict)
            or reflection.get("overall_quality") == "Unknown"
        )

        if reflection_unavailable:
            reflection_block = """Reflection Status: Unavailable (automated quality review did not complete)

                Overall Quality: Unknown
                Confidence: 0
                Summary: Reflection could not be generated reliably.
                Verdict: Assessment unavailable. Do NOT present this as a validated quality review."""
        else:
            strengths = "\n".join(f"- {item}" for item in reflection.get("strengths") or []) or "- None provided."
            weaknesses = "\n".join(f"- {item}" for item in reflection.get("weaknesses") or []) or "- None provided."
            missing_info = "\n".join(f"- {item}" for item in reflection.get("missing_information") or []) or "- None provided."
            reflection_block = f"""Overall Quality: {reflection["overall_quality"]}

                Confidence: {reflection["confidence"]}

                Summary:
                {reflection["summary"]}

                Strengths:
                {strengths}

                Weaknesses:
                {weaknesses}

                Missing Information:
                {missing_info}

                Verdict:
                {reflection["verdict"]}"""

        prompt = f"""
                You are given the outputs produced by previous specialized AI agents.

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

                Risk Assessment

                Overall Risk Level: {risk["level"]}

                Confidence: {risk["confidence"]}

                Summary:
                {risk["summary"]}

                Risk Factors:
                {chr(10).join(f"- {factor}" for factor in risk["factors"])}

                Reflection

                {reflection_block}

                Generate a clear, professional investment report using ONLY the information above.

                Follow EXACTLY this Markdown structure:

                # {stock["company"]} ({stock["ticker"]}) Investment Report

                ## Market Summary

                ## Technical Analysis

                ### SMA and EMA Analysis

                ### RSI and MACD Analysis

                ### Bollinger Bands Analysis

                ## News Summary

                ## Preliminary Analysis

                ## Risk Assessment

                ## Reflection

                ## Overall Recommendation

                ## Disclaimer

                Requirements:
                - Use '#' for the report title.
                - Use '##' for major sections.
                - Use '###' for subsections.
                - Leave one blank line after every heading.
                - Use bullet points for strengths, weaknesses, risk factors, and missing information.
                - Do NOT use underlined headings (=== or ---).
                - Return ONLY valid Markdown.
                """

        report = llm_service.chat(
            prompt,
            REPORT_SYSTEM_PROMPT,
            max_tokens=2000
        )

        return report


report_agent = ReportAgent()