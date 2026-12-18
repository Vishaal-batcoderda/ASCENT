import sys
import unittest
from datetime import datetime, timezone
from html import unescape
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.pdf_service import (  # noqa: E402
    MAX_LIST_ITEMS,
    MAX_TOTAL_TEXT,
    PDFResourceLimitError,
    _build_story,
    _inline_markup,
    _pdf_safe_text,
    assemble_report_content,
    build_report_pdf,
    format_financial_value,
    normalize_currency,
)
from app.routers.reports import _safe_download_filename  # noqa: E402


def make_report(**overrides):
    values = {
        "id": "report-id",
        "research_id": "research-id",
        "ticker": "AAPL",
        "company": "Apple Inc.",
        "query": "Assess the company's long-term prospects.",
        "created_at": datetime(2026, 12, 18, 12, 0, tzinfo=timezone.utc),
        "market": {
            "ticker": "AAPL",
            "company": "Apple Inc.",
            "current_price": 192.45,
            "price_source": "currentPrice",
            "market_cap": 3_000_000_000_000,
            "volume": 123456,
            "high_52_week": 200.0,
            "low_52_week": 150.0,
            "currency": "USD",
        },
        "technical": {
            "sma": 190.0,
            "ema": 191.0,
            "rsi": 55.0,
            "macd": -0.5,
            "bollinger": {"upper": 210.0, "middle": 190.0, "lower": 170.0},
        },
        "news": "News that the final report reconciled.",
        "analysis": "Earlier preliminary analysis.",
        "risk": {
            "level": "Medium",
            "confidence": 80,
            "dimensions": {
                "technical": "Medium",
                "market": "Low",
                "news": "High",
                "analysis": "Medium",
            },
            "summary": "Recorded risk summary.",
            "factors": ["Valuation risk"],
        },
        "reflection": {
            "overall_quality": "Good",
            "confidence": 75,
            "summary": "Recorded review summary.",
            "strengths": ["Evidence cited"],
            "weaknesses": ["Limited history"],
            "missing_information": ["Forward guidance"],
            "verdict": "Proceed cautiously.",
        },
        "report": (
            "# Apple Inc. (AAPL) Investment Report\n\n"
            "## Market Summary\n\n"
            "The supplied figures support a balanced discussion.\n\n"
            "## Technical Analysis\n\n"
            "Trend signals are mixed.\n\n"
            "## Risk Assessment\n\n"
            "The narrative reconciles the risk findings.\n\n"
            "## Reflection\n\n"
            "The narrative explains the review.\n\n"
            "## Disclaimer\n\n"
            "Historical limitations remain in this source disclaimer."
        ),
    }
    values.update(overrides)
    return SimpleNamespace(**values)


def block_headings(content):
    return [
        block["text"]
        for block in content["blocks"]
        if block["type"] == "heading"
    ]


class TestPDFService(unittest.TestCase):
    def test_complete_report_preserves_narrative_and_does_not_duplicate_sections(self):
        content = assemble_report_content(make_report())
        headings = block_headings(content)

        self.assertEqual(headings.count("Risk Assessment"), 1)
        self.assertEqual(headings.count("Reflection"), 1)
        self.assertEqual(headings[-1], "Disclaimer")
        rendered_paragraphs = [
            block.get("text", "")
            for block in content["blocks"]
            if block["type"] == "paragraph"
        ]
        self.assertIn(
            "The narrative reconciles the risk findings.",
            rendered_paragraphs,
        )
        self.assertNotIn("Recorded risk summary.", rendered_paragraphs)
        self.assertNotIn("Earlier preliminary analysis.", rendered_paragraphs)
        self.assertTrue(any("Market capitalization" in row[0]
                            for block in content["blocks"]
                            if block["type"] == "data_table"
                            for row in block["rows"]))

    def test_market_technical_news_and_market_only_partial_reports(self):
        market_only = assemble_report_content(
            make_report(report=None, technical=None, news=None, analysis=None,
                        risk=None, reflection=None)
        )
        self.assertIn("Market Summary", block_headings(market_only))
        self.assertNotIn("Technical Analysis", block_headings(market_only))

        technical_only = assemble_report_content(
            make_report(market=None, report=None, news=None, analysis=None,
                        risk=None, reflection=None)
        )
        self.assertIn("Technical Analysis", block_headings(technical_only))

        news_only = assemble_report_content(
            make_report(market=None, technical=None, report=None,
                        news="Relevant news.", analysis=None, risk=None,
                        reflection=None)
        )
        self.assertIn("News Summary", block_headings(news_only))
        self.assertNotIn("Market Summary", block_headings(news_only))
        self.assertEqual(news_only["title"], "Apple Inc. (AAPL) — News Summary")

    def test_partial_titles_use_available_content_and_do_not_invent_company(self):
        news_only = assemble_report_content(
            make_report(
                company=None,
                market=None,
                technical=None,
                report=None,
                news="Relevant news.",
                analysis=None,
                risk=None,
                reflection=None,
            )
        )
        self.assertEqual(news_only["title"], "AAPL — News Summary")

        nested_company = assemble_report_content(
            make_report(
                company=None,
                market={"company": "Nested Company", "current_price": 12.34},
                technical=None,
                report=None,
                news=None,
                analysis=None,
                risk=None,
                reflection=None,
            )
        )
        self.assertEqual(
            nested_company["title"],
            "Nested Company (AAPL) — Market Summary",
        )

        no_market_values = assemble_report_content(
            make_report(
                market={"currency": "USD"},
                technical=None,
                report=None,
                news=None,
                analysis=None,
                risk=None,
                reflection=None,
            )
        )
        self.assertNotIn("Market Summary", block_headings(no_market_values))
        self.assertEqual(no_market_values["title"], "Apple Inc. (AAPL) — Research Summary")

        mixed = assemble_report_content(
            make_report(
                market=None,
                technical=None,
                report=None,
                news="Relevant news.",
                analysis="A short preliminary analysis.",
                risk=None,
                reflection=None,
            )
        )
        self.assertEqual(mixed["title"], "Apple Inc. (AAPL) — Research Summary")

    def test_missing_narrative_includes_available_structured_assessments(self):
        content = assemble_report_content(make_report(report=None))
        headings = block_headings(content)
        self.assertIn("Risk Assessment", headings)
        self.assertIn("Reflection", headings)
        self.assertIn("Preliminary Analysis", headings)
        self.assertEqual(headings[-1], "Disclaimer")

    def test_narrative_sections_get_metrics_without_duplicate_prose(self):
        content = assemble_report_content(make_report())
        risk_head = content["blocks"].index(
            next(
                block for block in content["blocks"]
                if block["type"] == "heading"
                and block["text"] == "Risk Assessment"
            )
        )
        after = content["blocks"][risk_head + 1]
        self.assertEqual(after["type"], "data_table")
        self.assertIn(
            ("Recorded confidence", "80%"),
            after["rows"],
        )

    def test_structured_risk_prose_is_suppressed_when_any_final_narrative_exists(self):
        content = assemble_report_content(
            make_report(
                report="## Market Summary\n\nA complete narrative section.",
                risk={
                    "level": "High",
                    "confidence": 71,
                    "summary": "Raw agent-only risk summary.",
                    "factors": ["Raw agent-only risk factor."],
                },
                reflection=None,
                market=None,
                technical=None,
                news=None,
                analysis=None,
            )
        )
        texts = [
            block.get("text", "")
            for block in content["blocks"]
            if block["type"] == "paragraph"
        ]
        self.assertIn("A complete narrative section.", texts)
        self.assertNotIn("Raw agent-only risk summary.", texts)
        self.assertNotIn("Raw agent-only risk factor.", repr(content["blocks"]))
        self.assertIn("Risk Assessment", block_headings(content))

    def test_duplicate_sections_keep_their_contents_associated(self):
        content = assemble_report_content(
            make_report(
                market=None,
                technical=None,
                risk=None,
                reflection=None,
                report=(
                    "## Risk Assessment\n\nFirst risk detail.\n\n"
                    "## Market Summary\n\nMarket detail.\n\n"
                    "## Risk\n\nSecond risk detail."
                ),
            )
        )
        headings = block_headings(content)
        self.assertEqual(headings.count("Risk Assessment"), 1)
        risk_index = headings.index("Risk Assessment")
        market_index = headings.index("Market Summary")
        blocks = content["blocks"]
        risk_heading_position = next(
            index for index, block in enumerate(blocks)
            if block["type"] == "heading" and block["text"] == "Risk Assessment"
        )
        market_heading_position = next(
            index for index, block in enumerate(blocks)
            if block["type"] == "heading" and block["text"] == "Market Summary"
        )
        risk_text = " ".join(
            block.get("text", "")
            for block in blocks[risk_heading_position + 1:market_heading_position]
        )
        self.assertLess(risk_index, market_index)
        self.assertIn("First risk detail.", risk_text)
        self.assertIn("Second risk detail.", risk_text)

    def test_multiple_disclaimers_merge_and_remain_last(self):
        content = assemble_report_content(
            make_report(
                market=None,
                technical=None,
                risk=None,
                reflection=None,
                report=(
                    "## Disclaimer\n\nFirst disclaimer text.\n\n"
                    "## Appendix\n\nKeep this appendix.\n\n"
                    "## Disclaimers\n\nSecond disclaimer text."
                ),
            )
        )
        headings = block_headings(content)
        self.assertEqual(headings.count("Disclaimer"), 1)
        self.assertEqual(headings[-1], "Disclaimer")
        paragraphs = [
            block.get("text", "")
            for block in content["blocks"]
            if block["type"] == "paragraph"
        ]
        self.assertIn("First disclaimer text.", paragraphs)
        self.assertIn("Second disclaimer text.", paragraphs)
        self.assertIn("Keep this appendix.", paragraphs)

    def test_price_source_and_missing_currency_are_labeled_without_usd_assumption(self):
        content = assemble_report_content(
            make_report(
                report=None,
                technical=None,
                news=None,
                analysis=None,
                risk=None,
                reflection=None,
                market={
                    "current_price": 0,
                    "price_source": "previousClose",
                    "currency": None,
                    "market_cap": None,
                    "volume": 0,
                },
            )
        )
        table = next(
            block for block in content["blocks"]
            if block["type"] == "data_table"
        )
        self.assertIn(("Previous close", "0.00"), table["rows"])
        self.assertIn(("Trading volume", "0"), table["rows"])
        self.assertIn(
            ("Currency", "Not recorded; values shown without a currency symbol"),
            table["rows"],
        )
        self.assertNotIn("$", repr(table["rows"]))

    def test_invalid_assessment_metrics_are_not_presented_as_success(self):
        content = assemble_report_content(
            make_report(
                report=None,
                risk={
                    "level": "Unknown",
                    "confidence": 0,
                    "dimensions": {"technical": "Unknown"},
                    "summary": "",
                    "factors": [],
                },
                reflection={
                    "overall_quality": "Unknown",
                    "confidence": 0,
                    "summary": "",
                    "strengths": [],
                    "weaknesses": [],
                    "missing_information": [],
                },
                market=None,
                technical={"rsi": 0, "macd": -1, "sma": float("nan")},
                news=None,
                analysis=None,
            )
        )
        table_rows = [
            row
            for block in content["blocks"]
            if block["type"] == "data_table"
            for row in block["rows"]
        ]
        self.assertIn(("Recorded risk assessment", "Unavailable"), table_rows)
        self.assertIn(("Technical risk dimension", "Unavailable"), table_rows)
        self.assertIn(("Recorded reflection quality", "Unavailable"), table_rows)
        self.assertIn(("RSI", "0.00"), table_rows)
        self.assertIn(("MACD", "-1.00"), table_rows)
        self.assertFalse(any("confidence" in row[0].lower() for row in table_rows))
        self.assertNotIn("nan", repr(table_rows).lower())

    def test_currency_formatting_and_pence_units(self):
        self.assertEqual(format_financial_value(192.45, "USD"), "$192.45")
        self.assertEqual(format_financial_value(1450.25, "INR"), "INR 1,450.25")
        self.assertEqual(format_financial_value(150.2, "EUR"), "EUR 150.20")
        self.assertEqual(format_financial_value(2850, "JPY"), "JPY 2,850.00")
        self.assertEqual(format_financial_value(2850, "JPY", 0), "JPY 2,850")
        self.assertEqual(format_financial_value(123.4, "GBp"), "GBp 123.40")
        self.assertEqual(format_financial_value(123.4, "GBX"), "GBX 123.40")
        self.assertEqual(format_financial_value(192.45, None), "192.45")
        self.assertEqual(format_financial_value(float("inf"), "USD"), None)
        self.assertEqual(
            format_financial_value(0.34, "JPY", decimals=2),
            "JPY 0.34",
        )
        self.assertEqual(format_financial_value(-0.004, "JPY"), "JPY 0.00")
        self.assertEqual(normalize_currency("usd"), "USD")
        self.assertEqual(normalize_currency("GBp"), "GBp")
        self.assertEqual(normalize_currency("ZAC"), "ZAc")
        self.assertEqual(normalize_currency("CNH"), "CNH")
        self.assertIsNone(normalize_currency("US D"))
        self.assertIsNone(normalize_currency("ZZZ"))

        indian = assemble_report_content(
            make_report(
                market={
                    "current_price": 1450.25,
                    "price_source": "regularMarketPrice",
                    "currency": "INR",
                },
                technical={"sma": 1440.25, "rsi": 55, "macd": 1.5},
            )
        )
        rows = [
            row
            for block in indian["blocks"]
            if block["type"] == "data_table"
            for row in block["rows"]
        ]
        self.assertIn(("Regular market price", "INR 1,450.25"), rows)
        self.assertIn(("SMA", "INR 1,440.25"), rows)
        self.assertIn(("RSI", "55.00"), rows)
        self.assertIn(("MACD", "INR 1.50"), rows)
        self.assertFalse(any(row[0] == "RSI" and "INR" in row[1] for row in rows))

    def test_low_price_precision_and_unknown_market_cap_currency(self):
        content = assemble_report_content(
            make_report(
                report=None,
                technical=None,
                news=None,
                analysis=None,
                risk=None,
                reflection=None,
                market={
                    "current_price": 0.00042,
                    "high_52_week": 0.00051,
                    "market_cap": 987654321,
                    "currency": "GBp",
                },
            )
        )
        rows = [
            row
            for block in content["blocks"]
            if block["type"] == "data_table"
            for row in block["rows"]
        ]
        self.assertIn(("Reported price", "GBp 0.00042"), rows)
        self.assertIn(("52-week high", "GBp 0.00051"), rows)
        self.assertIn(("Market capitalization", "987,654,321"), rows)
        self.assertIn(
            (
                "Market capitalization currency",
                "Unavailable; denomination not recorded",
            ),
            rows,
        )

    def test_pdf_text_normalizes_unicode_and_unambiguous_currency_symbols(self):
        rendered = unescape(_pdf_safe_text(
            "A\u2011B\u00a0C\u2009D\u2212E \u2192 \u2190 \u2265 \u2264 "
            "\u2248 \u20b9 100"
        ))
        self.assertEqual(rendered, "A-B C D-E -> <- >= <= ~= INR 100")

    def test_markdown_emphasized_standalone_headings_render_without_markers(self):
        report = make_report(
            market=None,
            technical=None,
            risk=None,
            reflection=None,
            report=(
                "## Reflection\n\n**Strengths**\n\n"
                "## **Market Summary**\n\n**Bold** 5 * 3 * 2"
            ),
        )
        content = assemble_report_content(report)
        self.assertIn("Strengths", block_headings(content))
        self.assertIn("**Market Summary**", block_headings(content))
        _, story = _build_story(content)
        heading = next(
            item for item in story
            if getattr(item, "text", None) == "Strengths"
        )
        self.assertEqual(heading.style.fontName, "Helvetica-Bold")
        self.assertFalse(any("**Strengths**" in item.text
                             for item in story if hasattr(item, "text")))
        self.assertTrue(any(
            "<b>Market Summary</b>" in item.text
            for item in story if hasattr(item, "text")
        ))
        self.assertIn("5 * 3 * 2", _inline_markup("5 * 3 * 2", "USD"))
        _, plain_story = _build_story(content, plain_text=True)
        plain_text = " ".join(
            item.text for item in plain_story if hasattr(item, "text")
        )
        self.assertNotIn("**", plain_text)
        self.assertIn("5 * 3 * 2", plain_text)

    def test_markdown_hierarchy_lists_tables_and_disclaimer_last(self):
        report = make_report(
            market=None,
            technical=None,
            risk=None,
            reflection=None,
            report=(
                "# Investment Report\n\n"
                "## Market Summary\n\n"
                "**Bold** and *italic* are supported.\n\n"
                "1. First\n2. Second\n\n"
                "- Bullet\n\n"
                "| Metric | Value |\n| --- | --- |\n| Price | 12.30 |\n\n"
                "## Disclaimer\n\nDo not remove this limitation.\n\n"
                "## Appendix\n\nAdditional recorded text."
            ),
        )
        content = assemble_report_content(report)
        headings = block_headings(content)
        self.assertEqual(headings[-1], "Disclaimer")
        self.assertIn("Appendix", headings)
        self.assertTrue(any(block["type"] == "list" and block["ordered"]
                            for block in content["blocks"]))
        self.assertTrue(any(block["type"] == "list" and not block["ordered"]
                            for block in content["blocks"]))
        self.assertTrue(any(block["type"] == "markdown_table"
                            for block in content["blocks"]))
        self.assertNotIn("Investment Report", headings)

    def test_untrusted_markup_and_crossing_emphasis_are_safe(self):
        rendered = _inline_markup(
            "<script>alert(1)</script> **bold *crossed** emphasis* 5 * 3 * 2",
            "USD",
        )
        self.assertNotIn("<script>", rendered)
        self.assertIn("&lt;script&gt;", rendered)
        self.assertEqual(rendered.count("<b>"), rendered.count("</b>"))
        self.assertEqual(rendered.count("<i>"), rendered.count("</i>"))
        self.assertIn("5 * 3 * 2", rendered)

    def test_long_identity_and_paragraph_render_to_valid_pdf(self):
        report = make_report(
            company="An unusually long company name " * 12,
            query="A long question describing a research objective. " * 40,
            report="# A report\n\n" + ("Long but legitimate paragraph. " * 500),
        )
        pdf = build_report_pdf(report)
        self.assertTrue(pdf.read(5).startswith(b"%PDF-"))
        self.assertGreater(len(pdf.getvalue()), 1_000)

    def test_excessive_text_and_list_items_are_rejected(self):
        with self.assertRaises(PDFResourceLimitError):
            assemble_report_content(
                make_report(report="x" * (MAX_TOTAL_TEXT + 1))
            )

        list_report = "# Report\n\n" + "\n".join(
            f"- Item {index}" for index in range(MAX_LIST_ITEMS + 1)
        )
        with self.assertRaises(PDFResourceLimitError):
            assemble_report_content(make_report(report=list_report))

    def test_oversized_markdown_table_falls_back_to_paragraphs(self):
        table = (
            "| A | B | C | D | E | F | G |\n"
            "|---|---|---|---|---|---|---|\n"
            "| 1 | 2 | 3 | 4 | 5 | 6 | 7 |"
        )
        content = assemble_report_content(make_report(report=table))
        self.assertFalse(any(block["type"] == "markdown_table"
                             for block in content["blocks"]))
        self.assertTrue(any(block["type"] == "paragraph"
                            and "1 | 2 | 3" in block["text"]
                            for block in content["blocks"]))

    def test_download_filename_is_safe_ascii(self):
        filename = _safe_download_filename('../../AAPL"\r\n/evil')
        self.assertTrue(filename.isascii())
        self.assertNotIn("\r", filename)
        self.assertNotIn("\n", filename)
        self.assertNotIn("/", filename)
        self.assertTrue(filename.endswith("_Investment_Report.pdf"))

    def test_page_limit_returns_a_controlled_resource_error(self):
        long_text = "A page-filling paragraph. " * 2_500
        report = make_report(report=long_text, market=None, technical=None,
                             risk=None, reflection=None)
        with patch("app.services.pdf_service.MAX_PDF_PAGES", 1):
            with self.assertRaises(PDFResourceLimitError):
                build_report_pdf(report)

    def test_rendering_failure_uses_bounded_plain_text_fallback(self):
        report = make_report(
            market=None,
            technical=None,
            risk=None,
            reflection=None,
            report="Plain report content.",
        )
        with patch(
            "app.services.pdf_service._inline_markup",
            side_effect=ValueError("offline rendering failure"),
        ):
            pdf = build_report_pdf(report)
        self.assertTrue(pdf.read(5).startswith(b"%PDF-"))


if __name__ == "__main__":
    unittest.main()
