from datetime import timezone
import json

from fastapi import HTTPException
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models.report import Report
from app.schemas.reports import ReportCreate, ReportResponse, ReportSummary


class ReportService:

    def _deserialize_json(self, raw: str | None, field_name: str):
        if raw is None:
            return None
        try:
            return json.loads(raw)
        except json.JSONDecodeError as exc:
            raise HTTPException(
                status_code=500,
                detail=f"Stored report data is corrupted in field '{field_name}'.",
            ) from exc

    def _serialize_json(self, value) -> str | None:
        if value is None:
            return None
        return json.dumps(value)

    def _normalize_created_at(self, created_at):
        if created_at.tzinfo is None:
            return created_at.replace(tzinfo=timezone.utc)
        return created_at.astimezone(timezone.utc)

    def _to_report_response(self, report: Report) -> ReportResponse:
        return ReportResponse(
            id=report.id,
            ticker=report.ticker,
            company=report.company,
            query=report.query,
            created_at=self._normalize_created_at(report.created_at),
            risk_level=report.risk_level,
            quality=report.quality,
            market=self._deserialize_json(report.market, "market"),
            technical=self._deserialize_json(report.technical, "technical"),
            history=self._deserialize_json(report.history, "history"),
            news=report.news,
            analysis=report.analysis,
            risk=self._deserialize_json(report.risk, "risk"),
            reflection=self._deserialize_json(report.reflection, "reflection"),
            report=report.report,
        )

    def _to_report_summary(self, report: Report) -> ReportSummary:
        return ReportSummary(
            id=report.id,
            ticker=report.ticker,
            company=report.company,
            query=report.query,
            created_at=self._normalize_created_at(report.created_at),
            risk_level=report.risk_level,
            quality=report.quality,
        )

    def create_report(
        self,
        db: Session,
        data: ReportCreate
    ) -> ReportResponse:

        report = Report(
            ticker=data.ticker,
            company=data.company,
            query=data.query,

            risk_level=(
                data.risk.get("level")
                if isinstance(data.risk, dict)
                else None
            ),

            quality=(
                data.reflection.get("overall_quality")
                if isinstance(data.reflection, dict)
                else None
            ),

            market=self._serialize_json(data.market),
            technical=self._serialize_json(data.technical),
            history=self._serialize_json(data.history),

            news=data.news,
            analysis=data.analysis,

            risk=self._serialize_json(data.risk),
            reflection=self._serialize_json(data.reflection),

            report=data.report,
        )

        try:
            db.add(report)
            db.commit()
            db.refresh(report)
        except SQLAlchemyError as exc:
            db.rollback()
            raise HTTPException(
                status_code=500,
                detail="Failed to save report to database.",
            ) from exc

        return self._to_report_response(report)

    def get_report(
        self,
        db: Session,
        report_id: int
    ) -> ReportResponse | None:

        if report_id <= 0:
            return None

        report = (
            db.query(Report)
            .filter(Report.id == report_id)
            .first()
        )

        if report:
            return self._to_report_response(report)

        return None

    def get_reports(
        self,
        db: Session
    ) -> list[ReportSummary]:

        reports = (
            db.query(Report)
            .order_by(Report.created_at.desc(), Report.id.desc())
            .all()
        )

        return [
            self._to_report_summary(report)
            for report in reports
        ]


report_service = ReportService()