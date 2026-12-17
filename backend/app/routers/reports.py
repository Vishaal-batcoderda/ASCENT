from io import BytesIO

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
import re
from html import escape

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    ListFlowable,
    ListItem,
)

from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
)
from reportlab.lib import colors

from app.core.security import require_json_content_type, validate_trusted_origin
from app.database.database import get_db
from app.routers.auth import get_current_user
from app.schemas.auth import UserResponse
from app.schemas.reports import (
    ReportCreate,
    ReportResponse,
    ReportSummary,
)
from app.services.report_service import report_service


router = APIRouter(
    prefix="/reports",
    tags=["Reports"]
)


@router.post(
    "",
    response_model=ReportResponse,
    dependencies=[Depends(validate_trusted_origin), Depends(require_json_content_type)],
)
def create_report(
    data: ReportCreate,
    db=Depends(get_db),
    current_user: UserResponse = Depends(get_current_user),
):
    return report_service.create_report(
        db,
        data,
        owner_id=current_user.id,
    )


@router.get(
    "",
    response_model=list[ReportSummary]
)
def get_reports(
    db=Depends(get_db),
    current_user: UserResponse = Depends(get_current_user),
):
    return report_service.get_reports(db, owner_id=current_user.id)


@router.get(
    "/{report_id}",
    response_model=ReportResponse
)
def get_report(
    report_id: str,
    db=Depends(get_db),
    current_user: UserResponse = Depends(get_current_user),
):

    report = report_service.get_report(
        db,
        report_id,
        owner_id=current_user.id,
    )

    if not report:
        raise HTTPException(
            status_code=404,
            detail="Report not found."
        )

    return report


@router.delete(
    "/{report_id}",
    dependencies=[Depends(validate_trusted_origin)],
)
def delete_report(
    report_id: str,
    db=Depends(get_db),
    current_user: UserResponse = Depends(get_current_user),
):
    deleted = report_service.delete_report(
        db,
        report_id,
        owner_id=current_user.id,
    )

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Report not found.",
        )

    return {"deleted": True, "id": report_id}


def add_page_number(canvas, doc):

    canvas.saveState()

    canvas.setFont(
        "Helvetica",
        8
    )

    canvas.setFillColor(
        colors.HexColor("#777777")
    )

    canvas.drawString(
        20 * mm,
        12 * mm,
        "ASCENT • Investment Research"
    )

    canvas.drawRightString(
        190 * mm,
        12 * mm,
        f"Page {doc.page}"
    )

    canvas.restoreState()

def _format_inline(text):
    """Escape HTML-special chars, then apply bold-italic Markdown formatting."""
    text = escape(text)
    # Handle ***bold italic*** before ** and * to avoid mismatched tags
    text = re.sub(r"\*\*\*(.*?)\*\*\*", r"<b><i>\1</i></b>", text)
    text = re.sub(r"\*\*(.*?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"\*(.*?)\*", r"<i>\1</i>", text)
    return text

def markdown_to_story(markdown_text, section_style, body_style):
    story = []

    if not markdown_text:
        return story

    lines = markdown_text.splitlines()
    paragraph_lines = []
    bullet_items = []

    def flush_paragraph():
        if not paragraph_lines:
            return

        text = " ".join(
            line.strip()
            for line in paragraph_lines
        )

        text = _format_inline(text)

        story.append(
            Paragraph(
                text,
                body_style
            )
        )

        paragraph_lines.clear()

    def flush_bullets():
        if not bullet_items:
            return

        items = []

        for item in bullet_items:

            text = _format_inline(item.strip())

            items.append(
                ListItem(
                    Paragraph(
                        text,
                        body_style
                    ),
                    leftIndent=12
                )
            )

        story.append(
            ListFlowable(
                items,
                bulletType="bullet",
                start="circle",
                leftIndent=18,
                bulletFontSize=7,
            )
        )

        story.append(
            Spacer(1, 5)
        )

        bullet_items.clear()

    for line in lines:

        stripped = line.strip()

        # Blank line
        if not stripped:
            flush_paragraph()
            flush_bullets()
            continue

        # Markdown headings
        if stripped.startswith("#"):

            flush_paragraph()
            flush_bullets()

            heading = stripped.lstrip("#").strip()

            story.append(
                Paragraph(
                    _format_inline(heading),
                    section_style
                )
            )

            continue

        # Common report sections generated without Markdown heading markers
        section_names = {
            "strengths:",
            "weaknesses:",
            "missing information:",
            "overall recommendation",
            "disclaimer",
        }

        normalized = stripped.lower()

        if normalized in section_names:

            flush_paragraph()
            flush_bullets()

            story.append(
                Paragraph(
                    escape(stripped.rstrip(":")),
                    section_style
                )
            )

            continue

        # Bullet
        if stripped.startswith("- ") or stripped.startswith("* "):

            flush_paragraph()

            bullet_items.append(
                stripped[2:]
            )

            continue

        # Numbered list
        if re.match(r"^\d+\.\s+", stripped):

            flush_paragraph()

            item = re.sub(
                r"^\d+\.\s+",
                "",
                stripped
            )

            bullet_items.append(item)

            continue

        # Normal paragraph
        flush_bullets()

        paragraph_lines.append(stripped)

    flush_paragraph()
    flush_bullets()

    return story

def build_report_pdf(report):

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
        title=f"ASCENT Investment Research - {report.ticker}",
        author="ASCENT",
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=24,
        leading=30,
        textColor=colors.HexColor("#202020"),
        spaceAfter=8,
    )

    subtitle_style = ParagraphStyle(
        "Subtitle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10,
        leading=15,
        textColor=colors.HexColor("#666666"),
        spaceAfter=20,
    )

    section_style = ParagraphStyle(
        "Section",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=13,
        leading=18,
        textColor=colors.HexColor("#202020"),
        spaceBefore=14,
        spaceAfter=8,
    )

    body_style = ParagraphStyle(
        "Body",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=10,
        leading=17,
        textColor=colors.HexColor("#303030"),
        spaceAfter=8,
    )

    small_style = ParagraphStyle(
        "Small",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#666666"),
    )

    story = []

    # Header

    story.append(
        Paragraph(
            "ASCENT",
            title_style
        )
    )

    story.append(
        Paragraph(
            "INVESTMENT RESEARCH",
            subtitle_style
        )
    )

    # Metadata

    metadata = [
        [
            Paragraph(
                f"<b>{escape(str(report.ticker))}</b>",
                body_style
            ),
            Paragraph(
                escape(str(report.company or "Company")),
                body_style
            ),
        ],
        [
            Paragraph(
                "Research Question",
                small_style
            ),
            Paragraph(
                escape(str(report.query)),
                small_style
            ),
        ],
    ]

    metadata_table = Table(
        metadata,
        colWidths=[45 * mm, 125 * mm],
    )

    metadata_table.setStyle(
        TableStyle([
            (
                "BACKGROUND",
                (0, 0),
                (-1, -1),
                colors.HexColor("#F7F3EA"),
            ),
            (
                "BOX",
                (0, 0),
                (-1, -1),
                0.6,
                colors.HexColor("#D6A84F"),
            ),
            (
                "INNERGRID",
                (0, 0),
                (-1, -1),
                0.3,
                colors.HexColor("#DDDDDD"),
            ),
            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "TOP",
            ),
            (
                "LEFTPADDING",
                (0, 0),
                (-1, -1),
                8,
            ),
            (
                "RIGHTPADDING",
                (0, 0),
                (-1, -1),
                8,
            ),
            (
                "TOPPADDING",
                (0, 0),
                (-1, -1),
                8,
            ),
            (
                "BOTTOMPADDING",
                (0, 0),
                (-1, -1),
                8,
            ),
        ])
    )

    story.append(metadata_table)
    story.append(Spacer(1, 14))

    # Summary

    story.append(
        Paragraph(
            "RESEARCH SUMMARY",
            section_style
        )
    )

    if report.report:

        story.extend(
            markdown_to_story(
                report.report,
                section_style,
                body_style
            )
        )

    # Risk

    if report.risk:

        story.append(
            Paragraph(
                "RISK ASSESSMENT",
                section_style
            )
        )

        risk = report.risk

        risk_data = [
            [
                Paragraph("<b>Risk Level</b>", body_style),
                Paragraph(
                    escape(str(risk.get("level", "N/A"))),
                    body_style
                ),
            ],
            [
                Paragraph("<b>Confidence</b>", body_style),
                Paragraph(
                    f"{escape(str(risk.get('confidence', 'N/A')))}%",
                    body_style
                ),
            ],
            [
                Paragraph("<b>Summary</b>", body_style),
                Paragraph(
                    escape(str(risk.get("summary", "N/A"))),
                    body_style
                ),
            ],
        ]

        risk_table = Table(
            risk_data,
            colWidths=[45 * mm, 125 * mm],
        )

        risk_table.setStyle(
            TableStyle([
                (
                    "BOX",
                    (0, 0),
                    (-1, -1),
                    0.5,
                    colors.HexColor("#D0D0D0"),
                ),
                (
                    "INNERGRID",
                    (0, 0),
                    (-1, -1),
                    0.3,
                    colors.HexColor("#E0E0E0"),
                ),
                (
                    "VALIGN",
                    (0, 0),
                    (-1, -1),
                    "TOP",
                ),
                (
                    "BACKGROUND",
                    (0, 0),
                    (0, -1),
                    colors.HexColor("#F7F3EA"),
                ),
                (
                    "LEFTPADDING",
                    (0, 0),
                    (-1, -1),
                    8,
                ),
                (
                    "RIGHTPADDING",
                    (0, 0),
                    (-1, -1),
                    8,
                ),
                (
                    "TOPPADDING",
                    (0, 0),
                    (-1, -1),
                    7,
                ),
                (
                    "BOTTOMPADDING",
                    (0, 0),
                    (-1, -1),
                    7,
                ),
            ])
        )

        story.append(risk_table)

    # Reflection

    if report.reflection:

        story.append(
            Paragraph(
                "REFLECTION",
                section_style
            )
        )

        reflection = report.reflection

        story.append(
            Paragraph(
                (
                    f"<b>Quality:</b> "
                    f"{escape(str(reflection.get('overall_quality', 'N/A')))}"
                    f"<br/>"
                    f"<b>Confidence:</b> "
                    f"{escape(str(reflection.get('confidence', 'N/A')))}%"
                    f"<br/><br/>"
                    f"{escape(str(reflection.get('summary', '')))}"
                ),
                body_style
            )
        )

    document.build(
        story,
        onFirstPage=add_page_number,
        onLaterPages=add_page_number,
    )

    buffer.seek(0)

    return buffer


@router.get(
    "/{report_id}/pdf"
)
def export_report_pdf(
    report_id: str,
    db=Depends(get_db),
    current_user: UserResponse = Depends(get_current_user),
):

    report = report_service.get_report(
        db,
        report_id,
        owner_id=current_user.id,
    )

    if not report:
        raise HTTPException(
            status_code=404,
            detail="Report not found."
        )

    pdf = build_report_pdf(report)

    filename = (
        f"ASCENT_{report.ticker}_"
        f"Investment_Report.pdf"
    )

    return StreamingResponse(
        pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition":
                f'attachment; filename="{filename}"'
        },
    )