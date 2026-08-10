import json

from sqlalchemy.orm import Session

from app.models.report import Report
from app.schemas.reports import ReportCreate


class ReportService:

    def _deserialize_report(self, report: Report) -> Report:

        report.market = (
            json.loads(report.market)
            if report.market
            else None
        )

        report.technical = (
            json.loads(report.technical)
            if report.technical
            else None
        )

        report.history = (
            json.loads(report.history)
            if report.history
            else None
        )

        report.risk = (
            json.loads(report.risk)
            if report.risk
            else None
        )

        report.reflection = (
            json.loads(report.reflection)
            if report.reflection
            else None
        )

        return report

    def create_report(
        self,
        db: Session,
        data: ReportCreate
    ) -> Report:

        report = Report(
            ticker=data.ticker,
            company=data.company,
            query=data.query,

            risk_level=(
                data.risk.get("level")
                if data.risk
                else None
            ),

            quality=(
                data.reflection.get("overall_quality")
                if data.reflection
                else None
            ),

            market=json.dumps(data.market)
            if data.market
            else None,

            technical=json.dumps(data.technical)
            if data.technical
            else None,

            history=json.dumps(data.history)
            if data.history
            else None,

            news=data.news,
            analysis=data.analysis,

            risk=json.dumps(data.risk)
            if data.risk
            else None,

            reflection=json.dumps(data.reflection)
            if data.reflection
            else None,

            report=data.report,
        )

        db.add(report)
        db.commit()
        db.refresh(report)

        return self._deserialize_report(report)

    def get_report(
        self,
        db: Session,
        report_id: int
    ) -> Report | None:

        report = (
            db.query(Report)
            .filter(Report.id == report_id)
            .first()
        )

        if report:
            return self._deserialize_report(report)

        return None

    def get_reports(
        self,
        db: Session
    ) -> list[Report]:

        reports = (
            db.query(Report)
            .order_by(Report.created_at.desc())
            .all()
        )

        return [
            self._deserialize_report(report)
            for report in reports
        ]


report_service = ReportService()