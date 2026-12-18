import re

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from app.core.security import require_json_content_type, validate_trusted_origin
from app.database.database import get_db
from app.routers.auth import get_current_user
from app.schemas.auth import UserResponse
from app.schemas.reports import ReportCreate, ReportResponse, ReportSummary
from app.services.pdf_service import (
    PDFGenerationError,
    PDFResourceLimitError,
    build_report_pdf,
)
from app.services.report_service import report_service


router = APIRouter(prefix="/reports", tags=["Reports"])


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
    return report_service.create_report(db, data, owner_id=current_user.id)


@router.get("", response_model=list[ReportSummary])
def get_reports(
    db=Depends(get_db),
    current_user: UserResponse = Depends(get_current_user),
):
    return report_service.get_reports(db, owner_id=current_user.id)


@router.get("/{report_id}", response_model=ReportResponse)
def get_report(
    report_id: str,
    db=Depends(get_db),
    current_user: UserResponse = Depends(get_current_user),
):
    report = report_service.get_report(db, report_id, owner_id=current_user.id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found.")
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
        raise HTTPException(status_code=404, detail="Report not found.")
    return {"deleted": True, "id": report_id}


def _safe_download_filename(ticker: str) -> str:
    safe_ticker = re.sub(r"[^A-Za-z0-9._-]+", "_", ticker).strip("._-")
    if not safe_ticker:
        safe_ticker = "REPORT"
    return f"ASCENT_{safe_ticker}_Investment_Report.pdf"


@router.get("/{report_id}/pdf")
def export_report_pdf(
    report_id: str,
    db=Depends(get_db),
    current_user: UserResponse = Depends(get_current_user),
):
    report = report_service.get_report(db, report_id, owner_id=current_user.id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found.")

    try:
        pdf = build_report_pdf(report)
    except PDFResourceLimitError as exc:
        raise HTTPException(status_code=413, detail=str(exc)) from exc
    except PDFGenerationError:
        raise HTTPException(
            status_code=500,
            detail="Unable to generate this report as a PDF.",
        ) from None

    return StreamingResponse(
        pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition": (
                f'attachment; filename="{_safe_download_filename(report.ticker)}"'
            )
        },
    )
