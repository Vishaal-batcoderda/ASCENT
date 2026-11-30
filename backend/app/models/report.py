from datetime import datetime, timezone

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.database import Base


class Report(Base):

    __tablename__ = "reports"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    ticker: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    company: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    query: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    risk_level: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True
    )

    quality: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True
    )

    market: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    technical: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    history: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    news: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    analysis: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    risk: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    reflection: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    report: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )