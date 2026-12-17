from datetime import datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import HTTPException
from pymongo import DESCENDING
from pymongo.errors import DuplicateKeyError, PyMongoError

from app.schemas.reports import ReportCreate, ReportResponse, ReportSummary


class ReportService:

    def _normalize_created_at(self, created_at: datetime) -> datetime:
        if created_at.tzinfo is None:
            return created_at.replace(tzinfo=timezone.utc)
        return created_at.astimezone(timezone.utc)

    def _to_report_response(
        self,
        doc: dict,
        report_id: str | None = None,
    ) -> ReportResponse:
        resolved_id = report_id if report_id is not None else str(doc["_id"])
        return ReportResponse(
            id=resolved_id,
            research_id=doc["research_id"],
            ticker=doc["ticker"],
            company=doc.get("company"),
            query=doc["query"],
            created_at=self._normalize_created_at(doc["created_at"]),
            risk_level=doc.get("risk_level"),
            quality=doc.get("quality"),
            market=doc.get("market"),
            technical=doc.get("technical"),
            history=doc.get("history"),
            news=doc.get("news"),
            analysis=doc.get("analysis"),
            risk=doc.get("risk"),
            reflection=doc.get("reflection"),
            report=doc.get("report"),
        )

    def _to_report_summary(self, doc: dict) -> ReportSummary:
        return ReportSummary(
            id=str(doc["_id"]),
            research_id=doc.get("research_id"),
            ticker=doc["ticker"],
            company=doc.get("company"),
            query=doc["query"],
            created_at=self._normalize_created_at(doc["created_at"]),
            risk_level=doc.get("risk_level"),
            quality=doc.get("quality"),
        )

    def create_report(
        self,
        collection,
        data: ReportCreate,
        owner_id: str,
    ) -> ReportResponse:
        if not ObjectId.is_valid(owner_id):
            raise HTTPException(
                status_code=401,
                detail="Invalid user identity.",
            )

        owner_oid = ObjectId(owner_id)
        created_at = datetime.now(timezone.utc)

        document = {
            "owner_id": owner_oid,
            "research_id": data.research_id,
            "ticker": data.ticker,
            "company": data.company,
            "query": data.query,
            "created_at": created_at,
            "risk_level": (
                data.risk.get("level")
                if isinstance(data.risk, dict)
                else None
            ),
            "quality": (
                data.reflection.get("overall_quality")
                if isinstance(data.reflection, dict)
                else None
            ),
            "market": data.market,
            "technical": data.technical,
            "history": data.history,
            "news": data.news,
            "analysis": data.analysis,
            "risk": data.risk,
            "reflection": data.reflection,
            "report": data.report,
        }

        try:
            result = collection.insert_one(dict(document))
            return self._to_report_response(
                document,
                report_id=str(result.inserted_id),
            )
        except DuplicateKeyError:
            try:
                existing = collection.find_one(
                    {"owner_id": owner_oid, "research_id": data.research_id}
                )
            except PyMongoError:
                raise HTTPException(
                    status_code=500,
                    detail="Failed to save report to database.",
                ) from None

            if existing:
                return self._to_report_response(existing)

            raise HTTPException(
                status_code=409,
                detail="Duplicate report conflict.",
            ) from None
        except PyMongoError:
            raise HTTPException(
                status_code=500,
                detail="Failed to save report to database.",
            ) from None

    def get_report(
        self,
        collection,
        report_id: str,
        owner_id: str,
    ) -> ReportResponse | None:
        if (
            not isinstance(report_id, str)
            or not ObjectId.is_valid(report_id)
            or not isinstance(owner_id, str)
            or not ObjectId.is_valid(owner_id)
        ):
            return None

        try:
            doc = collection.find_one(
                {"_id": ObjectId(report_id), "owner_id": ObjectId(owner_id)}
            )
        except (PyMongoError, InvalidId):
            raise HTTPException(
                status_code=500,
                detail="Failed to retrieve report from database.",
            ) from None

        if not doc:
            return None

        return self._to_report_response(doc)

    def get_reports(self, collection, owner_id: str) -> list[ReportSummary]:
        if not isinstance(owner_id, str) or not ObjectId.is_valid(owner_id):
            return []

        projection = {
            "_id": 1,
            "research_id": 1,
            "ticker": 1,
            "company": 1,
            "query": 1,
            "created_at": 1,
            "risk_level": 1,
            "quality": 1,
        }

        try:
            cursor = collection.find(
                {"owner_id": ObjectId(owner_id)},
                projection,
            ).sort([("created_at", DESCENDING), ("_id", DESCENDING)])
            docs = list(cursor)
        except PyMongoError:
            raise HTTPException(
                status_code=500,
                detail="Failed to retrieve reports from database.",
            ) from None

        return [self._to_report_summary(doc) for doc in docs]

    def delete_report(
        self,
        collection,
        report_id: str,
        owner_id: str,
    ) -> bool:
        if (
            not isinstance(report_id, str)
            or not ObjectId.is_valid(report_id)
            or not isinstance(owner_id, str)
            or not ObjectId.is_valid(owner_id)
        ):
            return False

        try:
            result = collection.delete_one(
                {"_id": ObjectId(report_id), "owner_id": ObjectId(owner_id)}
            )
        except (PyMongoError, InvalidId):
            raise HTTPException(
                status_code=500,
                detail="Failed to delete report from database.",
            ) from None

        return result.deleted_count == 1


report_service = ReportService()
