from datetime import datetime, timezone

from pydantic import BaseModel, field_validator


def _ensure_utc_datetime(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


class ReportCreate(BaseModel):

    ticker: str
    company: str | None = None
    query: str

    market: dict | None = None
    technical: dict | None = None
    history: list[dict] | None = None
    news: str | None = None
    analysis: str | None = None
    risk: dict | None = None
    reflection: dict | None = None
    report: str | None = None

    @field_validator("ticker")
    @classmethod
    def validate_ticker(cls, value: str) -> str:
        cleaned = value.strip().upper()
        if not cleaned:
            raise ValueError("Ticker cannot be empty.")
        return cleaned

    @field_validator("query")
    @classmethod
    def validate_query(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Query cannot be empty.")
        return cleaned


class ReportResponse(ReportCreate):

    id: str
    created_at: datetime

    risk_level: str | None = None
    quality: str | None = None

    @field_validator("created_at", mode="after")
    @classmethod
    def normalize_created_at(cls, value: datetime) -> datetime:
        return _ensure_utc_datetime(value)


class ReportSummary(BaseModel):

    id: str
    ticker: str
    company: str | None = None
    query: str
    created_at: datetime

    risk_level: str | None = None
    quality: str | None = None

    @field_validator("created_at", mode="after")
    @classmethod
    def normalize_created_at(cls, value: datetime) -> datetime:
        return _ensure_utc_datetime(value)