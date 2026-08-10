from datetime import datetime

from pydantic import BaseModel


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


class ReportResponse(ReportCreate):

    id: int
    created_at: datetime

    risk_level: str | None = None
    quality: str | None = None

    class Config:
        from_attributes = True


class ReportSummary(BaseModel):

    id: int
    ticker: str
    company: str | None = None
    query: str
    created_at: datetime

    risk_level: str | None = None
    quality: str | None = None

    class Config:
        from_attributes = True