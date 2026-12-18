import math
import re
from collections.abc import Mapping
from datetime import datetime, timezone
from decimal import Decimal
from io import BytesIO
from numbers import Real
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    LongTable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
)
from reportlab.platypus.doctemplate import LayoutError

from app.core.currency import normalize_currency

MAX_TOTAL_TEXT = 200_000
MAX_LIST_ITEMS = 200
MAX_TABLE_ROWS = 100
MAX_TABLE_COLUMNS = 6
MAX_BLOCKS = 5_000
MAX_PDF_PAGES = 100

TEXT = colors.HexColor("#27272A")
HEADING = colors.HexColor("#18181B")
SECONDARY = colors.HexColor("#52525B")
GOLD_RULE = colors.HexColor("#C49A45")
CREAM = colors.HexColor("#F7F3EA")
HAIRLINE = colors.HexColor("#E4E4E7")

VALID_RISK_LEVELS = {"Low", "Medium", "High"}
VALID_REFLECTION_QUALITIES = {"Excellent", "Good", "Fair", "Poor"}


class PDFResourceLimitError(ValueError):
    """Raised when a report exceeds bounded PDF export limits."""


class PDFGenerationError(RuntimeError):
    """Raised when a PDF cannot be rendered, even with plain-text fallback."""


class _RenderBudget:
    def __init__(self):
        self.text_length = 0
        self.list_items = 0
        self.table_rows = 0
        self.blocks = 0

    def add_text(self, text: str) -> str:
        self.text_length += len(text)
        if self.text_length > MAX_TOTAL_TEXT:
            raise PDFResourceLimitError(
                "Report exceeds the maximum text size for PDF export."
            )
        return text

    def add_block(self) -> None:
        self.blocks += 1
        if self.blocks > MAX_BLOCKS:
            raise PDFResourceLimitError(
                "Report contains too many sections for PDF export."
            )

    def add_list_items(self, count: int) -> None:
        self.list_items += count
        if self.list_items > MAX_LIST_ITEMS:
            raise PDFResourceLimitError(
                "Report contains too many list items for PDF export."
            )

    def add_table_rows(self, count: int) -> None:
        self.table_rows += count
        if self.table_rows > MAX_TABLE_ROWS:
            raise PDFResourceLimitError(
                "Report contains too many table rows for PDF export."
            )


def _value(source, key: str, default=None):
    if isinstance(source, Mapping):
        return source.get(key, default)
    return getattr(source, key, default)


def _mapping(value) -> Mapping:
    return value if isinstance(value, Mapping) else {}


def _text(
    value,
    budget: _RenderBudget,
    default: str = "",
    count: bool = True,
) -> str:
    if not isinstance(value, str):
        return default
    return budget.add_text(value) if count else value


def _finite_number(value) -> float | int | None:
    if isinstance(value, bool) or not isinstance(value, Real):
        return None
    number = float(value)
    if not math.isfinite(number):
        return None
    return int(number) if isinstance(value, int) else number


def _valid_confidence(value) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    number = value
    return number if 0 <= number <= 100 else None


def format_financial_value(
    value,
    currency=None,
    decimals: int | None = None,
) -> str | None:
    number = _finite_number(value)
    if number is None:
        return None

    code = normalize_currency(currency)
    if decimals is None:
        decimals = 2
    if abs(number) < 0.5 * (10 ** -decimals):
        number = 0
    rendered = f"{number:,.{decimals}f}"
    if code == "USD":
        return f"${rendered}"
    if code:
        return f"{code} {rendered}"
    return rendered


def _quoted_price_decimals(value) -> int:
    number = _finite_number(value)
    if number is None:
        return 2
    decimal_value = Decimal(str(abs(number))).normalize()
    return max(2, min(12, max(0, -decimal_value.as_tuple().exponent)))


def _format_quoted_price(value, currency=None) -> str | None:
    return format_financial_value(
        value,
        currency,
        decimals=_quoted_price_decimals(value),
    )


def _source_label(source) -> str:
    if not isinstance(source, str):
        return "Reported price"
    return {
        "currentPrice": "Current price",
        "regularMarketPrice": "Regular market price",
        "previousClose": "Previous close",
    }.get(source, "Reported price")


def _structured_table(rows: list[tuple[str, str]], budget: _RenderBudget) -> dict | None:
    if not rows:
        return None
    budget.add_table_rows(len(rows))
    return {"type": "data_table", "rows": rows}


def _market_rows(market: Mapping, budget: _RenderBudget) -> list[tuple[str, str]]:
    currency = normalize_currency(market.get("currency"))
    market_cap_currency = normalize_currency(market.get("market_cap_currency"))
    rows = []

    price = _format_quoted_price(market.get("current_price"), currency)
    if price is not None:
        rows.append((_source_label(market.get("price_source")), price))

    market_cap = format_financial_value(
        market.get("market_cap"),
        market_cap_currency,
        decimals=0,
    )
    if market_cap is not None:
        rows.append(("Market capitalization", market_cap))
        rows.append((
            "Market capitalization currency",
            market_cap_currency or "Unavailable; denomination not recorded",
        ))

    for key, label in (
        ("high_52_week", "52-week high"),
        ("low_52_week", "52-week low"),
    ):
        value = _format_quoted_price(market.get(key), currency)
        if value is not None:
            rows.append((label, value))

    volume = _finite_number(market.get("volume"))
    if volume is not None:
        rows.append(("Trading volume", f"{volume:,}"))

    if not rows:
        return rows

    if currency is None:
        rows.append(("Currency", "Not recorded; values shown without a currency symbol"))
    else:
        rows.append(("Currency / quotation unit", currency))
    rows.append(("Quote timestamp", "Not recorded"))

    return rows


def _technical_rows(technical: Mapping, currency, budget: _RenderBudget):
    rows = []
    for key, label in (
        ("sma", "SMA"),
        ("ema", "EMA"),
        ("macd", "MACD"),
    ):
        value = format_financial_value(technical.get(key), currency, decimals=2)
        if value is not None:
            rows.append((label, value))

    rsi = format_financial_value(technical.get("rsi"), decimals=2)
    if rsi is not None:
        rows.append(("RSI", rsi))

    bollinger = _mapping(technical.get("bollinger"))
    for key, label in (
        ("upper", "Bollinger upper band"),
        ("middle", "Bollinger middle band"),
        ("lower", "Bollinger lower band"),
    ):
        value = format_financial_value(bollinger.get(key), currency, decimals=2)
        if value is not None:
            rows.append((label, value))
    return _structured_table(rows, budget)


def _risk_blocks(risk: Mapping, budget: _RenderBudget, narrative_exists: bool):
    level = risk.get("level")
    valid_level = isinstance(level, str) and level in VALID_RISK_LEVELS
    confidence = _valid_confidence(risk.get("confidence")) if valid_level else None
    rows = [("Recorded risk assessment", level if valid_level else "Unavailable")]
    if confidence is not None:
        rows.append(("Recorded confidence", f"{confidence}%"))

    dimensions = _mapping(risk.get("dimensions"))
    for dimension in ("technical", "market", "news", "analysis"):
        value = dimensions.get(dimension)
        if isinstance(value, str) and value in VALID_RISK_LEVELS:
            rows.append((f"{dimension.title()} risk dimension", value))
        elif value == "Unknown":
            rows.append((f"{dimension.title()} risk dimension", "Unavailable"))

    blocks = []
    table = _structured_table(rows, budget)
    if table:
        blocks.append(table)

    if not narrative_exists:
        summary = _text(risk.get("summary"), budget)
        if summary.strip():
            blocks.append({"type": "paragraph", "text": summary})

        factors = risk.get("factors")
        if isinstance(factors, list):
            _validate_list(factors, budget)
            items = [
                _text(item, budget).strip()
                for item in factors
                if isinstance(item, str) and item.strip()
            ]
            if items:
                blocks.append({"type": "list", "ordered": False, "items": items})
    return blocks


def _reflection_blocks(reflection: Mapping, budget: _RenderBudget, narrative_exists: bool):
    quality = reflection.get("overall_quality")
    valid_quality = (
        isinstance(quality, str)
        and quality in VALID_REFLECTION_QUALITIES
    )
    confidence = (
        _valid_confidence(reflection.get("confidence"))
        if valid_quality
        else None
    )
    rows = [("Recorded reflection quality", quality if valid_quality else "Unavailable")]
    if confidence is not None:
        rows.append(("Recorded confidence", f"{confidence}%"))

    blocks = []
    table = _structured_table(rows, budget)
    if table:
        blocks.append(table)

    if not narrative_exists:
        summary = _text(reflection.get("summary"), budget)
        if summary.strip():
            blocks.append({"type": "paragraph", "text": summary})
        for key, label in (
            ("strengths", "Strengths"),
            ("weaknesses", "Weaknesses"),
            ("missing_information", "Missing information"),
        ):
            items = reflection.get(key)
            if isinstance(items, list):
                _validate_list(items, budget)
                clean_items = [
                    _text(item, budget).strip()
                    for item in items
                    if isinstance(item, str) and item.strip()
                ]
                if clean_items:
                    blocks.append(
                        {"type": "heading", "level": 3, "text": label}
                    )
                    blocks.append(
                        {"type": "list", "ordered": False, "items": clean_items}
                    )
        verdict = _text(reflection.get("verdict"), budget)
        if verdict.strip():
            blocks.append({"type": "paragraph", "text": verdict})
    return blocks


def _validate_list(items: list, budget: _RenderBudget) -> None:
    budget.add_list_items(len(items))


def _normalize_heading(text: str) -> str:
    text = re.sub(r"^\s*\d+(?:\.\d+)*[\s.)-]+", "", text)
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def _strip_outer_emphasis(text: str) -> str:
    value = text.strip()
    for token in ("***", "___", "**", "__", "*", "_"):
        if (
            len(value) > len(token) * 2
            and value.startswith(token)
            and value.endswith(token)
        ):
            return value[len(token):-len(token)].strip()
    return value


def _parse_table_row(line: str) -> list[str]:
    value = line.strip()
    if value.startswith("|"):
        value = value[1:]
    if value.endswith("|"):
        value = value[:-1]
    return [cell.strip().replace(r"\|", "|") for cell in value.split("|")]


def _is_table_separator(line: str) -> bool:
    cells = _parse_table_row(line)
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells)


def _parse_markdown(text: str, budget: _RenderBudget) -> list[dict]:
    if not text:
        return []

    lines = text.splitlines()
    blocks = []
    paragraph = []
    index = 0

    def flush_paragraph():
        if paragraph:
            value = " ".join(line.strip() for line in paragraph).strip()
            if value:
                budget.add_text(value)
                budget.add_block()
                blocks.append({"type": "paragraph", "text": value})
            paragraph.clear()

    while index < len(lines):
        line = lines[index]
        stripped = line.strip()
        if not stripped:
            flush_paragraph()
            index += 1
            continue

        heading = re.match(r"^(#{1,6})\s+(.+?)\s*#*\s*$", stripped)
        if heading:
            flush_paragraph()
            value = heading.group(2).strip()
            budget.add_text(value)
            budget.add_block()
            blocks.append({
                "type": "heading",
                "level": min(len(heading.group(1)), 4),
                "text": value,
            })
            index += 1
            continue

        standalone_heading = _normalize_heading(stripped)
        if standalone_heading in _STANDALONE_HEADINGS:
            flush_paragraph()
            level = 3 if standalone_heading in {
                "strengths",
                "weaknesses",
                "missing information",
            } else 2
            budget.add_text(stripped)
            budget.add_block()
            blocks.append({
                "type": "heading",
                "level": level,
                "text": _strip_outer_emphasis(stripped.rstrip(":")),
            })
            index += 1
            continue

        is_list_item = re.match(r"^(?:[-*+]|\d+[.)])\s+(.+)$", stripped)
        if is_list_item:
            flush_paragraph()
            ordered = bool(re.match(r"^\d+[.)]", stripped))
            items = []
            while index < len(lines):
                match = re.match(r"^(?:[-*+]|\d+[.)])\s+(.+)$", lines[index].strip())
                item_ordered = bool(
                    re.match(r"^\d+[.)]", lines[index].strip())
                ) if match else None
                if not match or item_ordered != ordered:
                    break
                item = match.group(1).strip()
                budget.add_text(item)
                items.append(item)
                index += 1
            budget.add_list_items(len(items))
            budget.add_block()
            blocks.append({"type": "list", "ordered": ordered, "items": items})
            continue

        if (
            "|" in stripped
            and index + 1 < len(lines)
            and _is_table_separator(lines[index + 1])
        ):
            flush_paragraph()
            header = _parse_table_row(stripped)
            rows = [header]
            cursor = index + 2
            while cursor < len(lines) and "|" in lines[cursor]:
                rows.append(_parse_table_row(lines[cursor]))
                cursor += 1
            cells = max((len(row) for row in rows), default=0)
            oversized = (
                len(rows) - 1 > MAX_TABLE_ROWS
                or cells > MAX_TABLE_COLUMNS
                or any(sum(len(cell) for cell in row) > 1_200 for row in rows)
            )
            if oversized:
                fallback = [
                    " | ".join(row)
                    for row in rows
                ]
                if len(fallback) > MAX_BLOCKS - budget.blocks:
                    raise PDFResourceLimitError(
                        "Report contains too many rows for PDF export."
                    )
                budget.add_text("\n".join(fallback))
                for _ in fallback:
                    budget.add_block()
                blocks.extend(
                    {"type": "paragraph", "text": value}
                    for value in fallback
                )
            else:
                normalized_rows = [
                    row + [""] * (cells - len(row))
                    for row in rows
                ]
                for row in normalized_rows:
                    for cell in row:
                        budget.add_text(cell)
                budget.add_table_rows(len(normalized_rows) - 1)
                budget.add_block()
                blocks.append({"type": "markdown_table", "rows": normalized_rows})
            index = cursor
            continue

        paragraph.append(line)
        index += 1

    flush_paragraph()
    return blocks


def _heading_index(blocks: list[dict], names: set[str]) -> int | None:
    for index, block in enumerate(blocks):
        if (
            block["type"] == "heading"
            and block["level"] <= 2
            and _normalize_heading(block["text"]) in names
        ):
            return index
    return None


_SECTION_NAMES = {
    "market": {"market summary", "market overview", "market"},
    "technical": {"technical analysis", "technical indicators", "technical"},
    "news": {"news summary", "news"},
    "analysis": {"preliminary analysis", "analysis", "overall opinion"},
    "risk": {"risk assessment", "risk"},
    "reflection": {"reflection"},
    "disclaimer": {"disclaimer", "disclaimers"},
}
_STANDALONE_HEADINGS = {
    "market summary",
    "market overview",
    "market",
    "technical analysis",
    "technical indicators",
    "technical",
    "news summary",
    "news",
    "preliminary analysis",
    "analysis",
    "overall opinion",
    "overall recommendation",
    "recommendation",
    "risk assessment",
    "risk",
    "reflection",
    "disclaimer",
    "disclaimers",
    "strengths",
    "weaknesses",
    "missing information",
}


def _insert_after_heading(blocks: list[dict], index: int, additions: list[dict]):
    return blocks[: index + 1] + additions + blocks[index + 1 :]


def _create_section(title: str, content: list[dict]) -> list[dict]:
    if not content:
        return []
    return [{"type": "heading", "level": 2, "text": title}] + content


def _merge_duplicate_sections(blocks: list[dict]) -> list[dict]:
    sections = []
    current = []

    for block in blocks:
        if block["type"] == "heading" and block["level"] <= 2:
            if current:
                sections.append(current)
            current = [block]
        else:
            current.append(block)

    if current:
        sections.append(current)

    merged = []
    first_section = {}
    section_names = ("risk", "reflection", "disclaimer")
    for section_blocks in sections:
        heading = section_blocks[0]
        normalized = (
            _normalize_heading(heading["text"])
            if heading["type"] == "heading"
            else ""
        )
        section_name = next(
            (
                name
                for name in section_names
                if normalized in _SECTION_NAMES[name]
            ),
            None,
        )
        if section_name in first_section:
            merged[first_section[section_name]].extend(section_blocks[1:])
            continue
        if section_name:
            first_section[section_name] = len(merged)
        merged.append(section_blocks)

    return [block for section in merged for block in section]


def _place_disclaimer_last(blocks: list[dict], budget: _RenderBudget):
    start = _heading_index(blocks, _SECTION_NAMES["disclaimer"])
    disclaimer_blocks = []
    if start is not None:
        end = len(blocks)
        for index in range(start + 1, len(blocks)):
            block = blocks[index]
            if block["type"] == "heading" and block["level"] <= 2:
                end = index
                break
        disclaimer_blocks = blocks[start:end]
        blocks = blocks[:start] + blocks[end:]

    if not disclaimer_blocks:
        budget.add_block()
        disclaimer_blocks = [{
            "type": "heading",
            "level": 2,
            "text": "Disclaimer",
        }]

    disclaimer_text = (
        "This AI-generated research is for informational purposes only, "
        "is not financial advice, and AI-reported confidence is not a "
        "statistically calibrated probability."
    )
    if not any(
        block["type"] == "paragraph"
        and "statistically calibrated probability" in block.get("text", "").lower()
        for block in disclaimer_blocks
    ):
        budget.add_text(disclaimer_text)
        budget.add_block()
        disclaimer_blocks.append({"type": "paragraph", "text": disclaimer_text})

    return blocks + disclaimer_blocks


def assemble_report_content(report) -> dict:
    budget = _RenderBudget()
    ticker = _text(_value(report, "ticker"), budget, "Unknown")
    company_value = _value(report, "company")
    if not isinstance(company_value, str) or not company_value.strip():
        company_value = _mapping(_value(report, "market")).get("company")
    company = (
        _text(company_value, budget).strip()
        if isinstance(company_value, str) and company_value.strip()
        else None
    )
    query = _text(_value(report, "query"), budget)
    created_at = _value(report, "created_at")
    if isinstance(created_at, datetime):
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)
        else:
            created_at = created_at.astimezone(timezone.utc)
        created_at_text = created_at.strftime("%Y-%m-%d %H:%M UTC")
    else:
        created_at_text = "Unavailable"

    market = _mapping(_value(report, "market"))
    technical = _mapping(_value(report, "technical"))
    risk = _mapping(_value(report, "risk"))
    reflection = _mapping(_value(report, "reflection"))
    currency = normalize_currency(market.get("currency"))
    narrative = _text(_value(report, "report"), budget, count=False)
    blocks = _parse_markdown(narrative, budget)
    blocks = _merge_duplicate_sections(blocks)
    narrative_exists = bool(narrative.strip())

    if blocks and blocks[0]["type"] == "heading" and blocks[0]["level"] == 1:
        normalized_title = _normalize_heading(blocks[0]["text"])
        if (
            "investment report" in normalized_title
            or (
                company
                and _normalize_heading(ticker) in normalized_title.split()
                and _normalize_heading(company) in normalized_title
            )
        ):
            blocks.pop(0)

    market_table = _structured_table(_market_rows(market, budget), budget) if market else None
    technical_table = _technical_rows(technical, currency, budget) if technical else None
    risk_content = _risk_blocks(
        risk,
        budget,
        narrative_exists=narrative_exists,
    ) if risk else []
    reflection_content = _reflection_blocks(
        reflection,
        budget,
        narrative_exists=narrative_exists,
    ) if reflection else []

    additions = {
        "market": [market_table] if market_table else [],
        "technical": [technical_table] if technical_table else [],
        "risk": risk_content,
        "reflection": reflection_content,
    }

    missing_sections = []
    for section, content in additions.items():
        index = _heading_index(blocks, _SECTION_NAMES[section])
        if index is not None:
            blocks = _insert_after_heading(blocks, index, content)
        elif content and narrative_exists:
            title = {
                "market": "Market Summary",
                "technical": "Technical Analysis",
                "risk": "Risk Assessment",
                "reflection": "Reflection",
            }[section]
            missing_sections.extend(_create_section(title, content))

    if not narrative_exists:
        partial_sections = []
        for key, title in (
            ("market", "Market Summary"),
            ("technical", "Technical Analysis"),
        ):
            content = additions[key]
            if content:
                partial_sections.extend(_create_section(title, content))

        for key, title, source_key in (
            ("news", "News Summary", "news"),
            ("analysis", "Preliminary Analysis", "analysis"),
        ):
            source = _text(_value(report, source_key), budget, count=False)
            parsed = _parse_markdown(source, budget) if source.strip() else []
            if parsed:
                partial_sections.extend(_create_section(title, parsed))

        partial_sections.extend(_create_section("Risk Assessment", risk_content))
        partial_sections.extend(_create_section("Reflection", reflection_content))
        blocks = partial_sections
    else:
        disclaimer_index = _heading_index(blocks, _SECTION_NAMES["disclaimer"])
        if disclaimer_index is None:
            blocks.extend(missing_sections)
        else:
            blocks = (
                blocks[:disclaimer_index]
                + missing_sections
                + blocks[disclaimer_index:]
            )

    blocks = _place_disclaimer_last(blocks, budget)

    if narrative_exists:
        report_title = (
            f"{company} ({ticker}) Investment Research Report"
            if company
            else f"{ticker} Investment Research Report"
        )
    else:
        available_sections = {
            "Market Summary": bool(additions["market"]),
            "Technical Analysis": bool(additions["technical"]),
            "News Summary": (
                isinstance(_value(report, "news"), str)
                and bool(_value(report, "news").strip())
            ),
            "Preliminary Analysis": (
                isinstance(_value(report, "analysis"), str)
                and bool(_value(report, "analysis").strip())
            ),
            "Risk Assessment": bool(risk_content),
            "Reflection": bool(reflection_content),
        }
        present = [
            title for title, available in available_sections.items() if available
        ]
        partial_title = (
            present[0]
            if len(present) == 1
            else "Research Summary"
        )
        identity = f"{company} ({ticker})" if company else ticker
        report_title = f"{identity} — {partial_title}"

    return {
        "ticker": ticker,
        "company": company,
        "title": report_title,
        "query": query,
        "created_at": created_at_text,
        "currency": currency,
        "blocks": blocks,
        "text_length": budget.text_length,
    }


def _pdf_safe_text(value: str, currency: str | None = None) -> str:
    text = str(value).replace("\r", " ").replace("\n", " ")
    text = text.translate(str.maketrans({
        "\u2010": "-",
        "\u2011": "-",
        "\u2012": "-",
        "\u2013": "-",
        "\u2014": "-",
        "\u2212": "-",
        "\u00a0": " ",
        "\u2007": " ",
        "\u2009": " ",
        "\u202f": " ",
        "\u2190": "<-",
        "\u2192": "->",
        "\u2264": "<=",
        "\u2265": ">=",
        "\u2248": "~=",
    }))
    currency_symbols = {
        "\u20b9": "INR",
        "\u20a9": "KRW",
        "\u20bd": "RUB",
        "\u20ba": "TRY",
        "\u20ab": "VND",
        "\u20a6": "NGN",
        "\u20b4": "UAH",
        "\u20ad": "LAK",
        "\u20ae": "MNT",
        "\u20bc": "AZN",
        "\u20b2": "PYG",
        "\u20a1": "CRC",
    }
    for symbol, code in currency_symbols.items():
        text = text.replace(symbol, code)
    if currency:
        glyph_replacements = {
            "INR": {"₹": "INR"},
            "EUR": {"€": "EUR"},
            "JPY": {"¥": "JPY"},
            "GBP": {"£": "GBP"},
            "KRW": {"₩": "KRW"},
            "RUB": {"₽": "RUB"},
            "TRY": {"₺": "TRY"},
        }
        for glyph, replacement in glyph_replacements.get(currency, {}).items():
            text = text.replace(glyph, replacement)

    output = []
    for char in text:
        code = ord(char)
        if code < 32 or code == 127:
            output.append(" ")
            continue
        try:
            char.encode("cp1252")
            output.append(char)
        except UnicodeEncodeError:
            output.append(f"[U+{code:04X}]")
    return escape("".join(output))


def _inline_markup(value: str, currency: str | None, depth: int = 0) -> str:
    if depth > 8:
        return _pdf_safe_text(value, currency)

    tokens = ("***", "___", "**", "__", "*", "_")
    result = []
    index = 0
    plain_start = 0

    while index < len(value):
        token = next(
            (candidate for candidate in tokens if value.startswith(candidate, index)),
            None,
        )
        if token is None:
            index += 1
            continue

        if index > 0 and value[index - 1] == "\\":
            index += len(token)
            continue
        content_start = index + len(token)
        if content_start >= len(value) or value[content_start].isspace():
            index += len(token)
            continue

        close = value.find(token, content_start)
        while close >= 0 and (
            close == content_start
            or value[close - 1].isspace()
            or (
                token in {"*", "_"}
                and close + len(token) < len(value)
                and value[close + len(token)] in "*_"
            )
        ):
            close = value.find(token, close + len(token))

        if close < 0:
            index += len(token)
            continue

        if index > plain_start:
            result.append(_pdf_safe_text(value[plain_start:index], currency))
        inner = _inline_markup(value[content_start:close], currency, depth + 1)
        if token in {"***", "___"}:
            result.append(f"<b><i>{inner}</i></b>")
        elif token in {"**", "__"}:
            result.append(f"<b>{inner}</b>")
        else:
            result.append(f"<i>{inner}</i>")
        index = close + len(token)
        plain_start = index

    if plain_start < len(value):
        result.append(_pdf_safe_text(value[plain_start:], currency))
    return "".join(result)


def _strip_inline_markup(value: str, depth: int = 0) -> str:
    if depth > 8:
        return value

    tokens = ("***", "___", "**", "__", "*", "_")
    result = []
    index = 0
    plain_start = 0

    while index < len(value):
        token = next(
            (candidate for candidate in tokens if value.startswith(candidate, index)),
            None,
        )
        if token is None:
            index += 1
            continue
        if index > 0 and value[index - 1] == "\\":
            index += len(token)
            continue

        content_start = index + len(token)
        if content_start >= len(value) or value[content_start].isspace():
            index += len(token)
            continue

        close = value.find(token, content_start)
        while close >= 0 and (
            close == content_start
            or value[close - 1].isspace()
            or (
                token in {"*", "_"}
                and close + len(token) < len(value)
                and value[close + len(token)] in "*_"
            )
        ):
            close = value.find(token, close + len(token))

        if close < 0:
            index += len(token)
            continue

        result.append(value[plain_start:index])
        result.append(
            _strip_inline_markup(value[content_start:close], depth + 1)
        )
        index = close + len(token)
        plain_start = index

    result.append(value[plain_start:])
    return "".join(result)


def _styles():
    sample = getSampleStyleSheet()
    return {
        "brand": ParagraphStyle(
            "AscentBrand",
            parent=sample["Normal"],
            fontName="Helvetica-Bold",
            fontSize=11,
            leading=14,
            textColor=HEADING,
            spaceAfter=2,
        ),
        "title": ParagraphStyle(
            "AscentTitle",
            parent=sample["Title"],
            fontName="Helvetica-Bold",
            fontSize=24,
            leading=29,
            textColor=HEADING,
            alignment=TA_LEFT,
            spaceAfter=5,
            keepWithNext=True,
        ),
        "metadata": ParagraphStyle(
            "AscentMetadata",
            parent=sample["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=13,
            textColor=SECONDARY,
            spaceAfter=5,
        ),
        "label": ParagraphStyle(
            "AscentLabel",
            parent=sample["Normal"],
            fontName="Helvetica-Bold",
            fontSize=9,
            leading=12,
            textColor=SECONDARY,
            spaceBefore=5,
            spaceAfter=3,
        ),
        "body": ParagraphStyle(
            "AscentBody",
            parent=sample["BodyText"],
            fontName="Helvetica",
            fontSize=11,
            leading=15.5,
            textColor=TEXT,
            spaceAfter=8,
            splitLongWords=1,
        ),
        "h1": ParagraphStyle(
            "AscentSection",
            parent=sample["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=17,
            leading=21,
            textColor=HEADING,
            spaceBefore=13,
            spaceAfter=7,
            keepWithNext=True,
        ),
        "h2": ParagraphStyle(
            "AscentSubsection",
            parent=sample["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=13,
            leading=17,
            textColor=HEADING,
            spaceBefore=10,
            spaceAfter=5,
            keepWithNext=True,
        ),
        "h3": ParagraphStyle(
            "AscentMinor",
            parent=sample["Heading3"],
            fontName="Helvetica-Bold",
            fontSize=11,
            leading=15,
            textColor=HEADING,
            spaceBefore=8,
            spaceAfter=4,
            keepWithNext=True,
        ),
        "table": ParagraphStyle(
            "AscentTable",
            parent=sample["Normal"],
            fontName="Helvetica",
            fontSize=10,
            leading=13,
            textColor=TEXT,
            splitLongWords=1,
        ),
        "table_header": ParagraphStyle(
            "AscentTableHeader",
            parent=sample["Normal"],
            fontName="Helvetica-Bold",
            fontSize=10,
            leading=13,
            textColor=HEADING,
            splitLongWords=1,
        ),
    }


def _make_table(
    rows: list[list[str]],
    style,
    width: float,
    markdown=False,
    currency=None,
):
    if not rows:
        return None
    cols = len(rows[0])
    col_width = width / cols
    data = []
    for row_index, row in enumerate(rows):
        cells = []
        for cell in row:
            paragraph_style = style["table_header"] if markdown and row_index == 0 else style["table"]
            cells.append(Paragraph(_inline_markup(cell, currency), paragraph_style))
        data.append(cells)

    table = LongTable(
        data,
        colWidths=[col_width] * cols,
        repeatRows=1 if markdown else 0,
        splitByRow=1,
        hAlign="LEFT",
    )
    commands = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LINEBELOW", (0, 0), (-1, -1), 0.35, HAIRLINE),
    ]
    if markdown:
        commands.extend([
            ("BACKGROUND", (0, 0), (-1, 0), CREAM),
            ("BOX", (0, 0), (-1, -1), 0.4, HAIRLINE),
        ])
    else:
        commands.extend([
            ("BACKGROUND", (0, 0), (0, -1), CREAM),
            ("LINEBELOW", (0, 0), (-1, 0), 0.6, GOLD_RULE),
        ])
    table.setStyle(commands)
    return table


def _draw_page(canvas, document):
    if document.page > MAX_PDF_PAGES:
        raise PDFResourceLimitError(
            "Report exceeds the maximum page count for PDF export."
        )
    canvas.saveState()
    canvas.setStrokeColor(GOLD_RULE)
    canvas.setLineWidth(0.5)
    canvas.line(
        document.leftMargin,
        15 * mm,
        A4[0] - document.rightMargin,
        15 * mm,
    )
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(SECONDARY)
    canvas.drawString(document.leftMargin, 10 * mm, "ASCENT | Investment Research")
    canvas.drawRightString(
        A4[0] - document.rightMargin,
        10 * mm,
        f"Page {document.page}",
    )
    canvas.restoreState()


def _build_story(content: dict, plain_text: bool = False):
    styles = _styles()
    doc = SimpleDocTemplate(
        BytesIO(),
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=22 * mm,
        bottomMargin=20 * mm,
        title=f"ASCENT Investment Research - {content['ticker']}",
        author="ASCENT",
    )
    available_width = A4[0] - doc.leftMargin - doc.rightMargin
    story = [
        Paragraph("ASCENT", styles["brand"]),
        Paragraph(
            _pdf_safe_text(content["title"], content["currency"]),
            styles["title"],
        ),
        Paragraph(
            f"<b>Report creation date (UTC):</b> "
            f"{_pdf_safe_text(content['created_at'])}",
            styles["metadata"],
        ),
        Paragraph("Original research question", styles["label"]),
        Paragraph(
            _pdf_safe_text(
                _strip_inline_markup(content["query"]),
                content["currency"],
            )
            if plain_text
            else _inline_markup(content["query"], content["currency"]),
            styles["body"],
        ),
        Spacer(1, 5),
    ]

    for block in content["blocks"]:
        kind = block["type"]
        if kind == "heading":
            level = block["level"]
            style = styles["h1"] if level <= 2 else styles["h2"] if level == 3 else styles["h3"]
            story.append(
                Paragraph(
                    _pdf_safe_text(
                        _strip_inline_markup(block["text"]),
                        content["currency"],
                    )
                    if plain_text
                    else _inline_markup(block["text"], content["currency"]),
                    style,
                )
            )
        elif kind == "paragraph":
            text = (
                _pdf_safe_text(
                    _strip_inline_markup(block["text"]),
                    content["currency"],
                )
                if plain_text
                else _inline_markup(block["text"], content["currency"])
            )
            story.append(Paragraph(text, styles["body"]))
        elif kind == "list":
            list_style = ParagraphStyle(
                "AscentListItem",
                parent=styles["body"],
                leftIndent=14,
                firstLineIndent=-14,
            )
            for position, item in enumerate(block["items"], start=1):
                text = (
                    _pdf_safe_text(
                        _strip_inline_markup(item),
                        content["currency"],
                    )
                    if plain_text
                    else _inline_markup(item, content["currency"])
                )
                prefix = f"{position}. " if block["ordered"] else "• "
                story.append(
                    Paragraph(
                        f"{prefix}{text}",
                        list_style,
                    )
                )
        elif kind in {"data_table", "markdown_table"}:
            rows = block["rows"]
            if kind == "data_table":
                rows = [[label, value] for label, value in rows]
            if plain_text:
                for row in rows:
                    story.append(Paragraph(
                        _pdf_safe_text(
                            _strip_inline_markup(" | ".join(row)),
                            content["currency"],
                        ),
                        styles["body"],
                    ))
            else:
                table = _make_table(
                    rows,
                    styles,
                    available_width,
                    markdown=kind == "markdown_table",
                    currency=content["currency"],
                )
                if table is not None:
                    story.extend([table, Spacer(1, 6)])

    return doc, story


def build_report_pdf(report) -> BytesIO:
    content = assemble_report_content(report)
    last_error = None

    for plain_text in (False, True):
        try:
            doc, story = _build_story(content, plain_text=plain_text)
            output = doc.filename
            doc.build(story, onFirstPage=_draw_page, onLaterPages=_draw_page)
            output.seek(0)
            return output
        except PDFResourceLimitError:
            raise
        except (
            ValueError,
            TypeError,
            KeyError,
            AttributeError,
            IndexError,
            UnicodeEncodeError,
            LayoutError,
        ) as exc:
            last_error = exc

    raise PDFGenerationError("Unable to render the report as a PDF.") from last_error
