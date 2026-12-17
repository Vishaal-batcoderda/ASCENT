from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _ensure_utc_datetime(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


class ReportCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    research_id: str = Field(min_length=1, max_length=128)
    ticker: str = Field(min_length=1, max_length=20)
    company: str | None = Field(default=None, max_length=255)
    query: str = Field(min_length=1, max_length=2000)

    market: dict | None = None
    technical: dict | None = None
    history: list[dict] | None = Field(default=None, max_length=1000)
    news: str | None = Field(default=None, max_length=20000)
    analysis: str | None = Field(default=None, max_length=50000)
    risk: dict | None = None
    reflection: dict | None = None
    report: str | None = Field(default=None, max_length=100000)

    @field_validator("research_id")
    @classmethod
    def validate_research_id(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("research_id cannot be empty.")
        return cleaned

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
    research_id: str | None = None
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
