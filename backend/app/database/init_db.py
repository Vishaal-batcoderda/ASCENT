from pymongo import ASCENDING, DESCENDING

from app.database.database import (
    REPORTS_COLLECTION,
    SESSIONS_COLLECTION,
    USERS_COLLECTION,
)


def init_db(db) -> None:
    """Create required MongoDB indexes for reports, users, and sessions."""
    reports = db[REPORTS_COLLECTION]
    reports.create_index(
        [("owner_id", ASCENDING), ("created_at", DESCENDING), ("_id", DESCENDING)],
        name="idx_reports_owner_created_at_id_desc",
    )
    reports.create_index(
        [("owner_id", ASCENDING), ("research_id", ASCENDING)],
        name="uniq_reports_owner_research_id",
        unique=True,
        partialFilterExpression={
            "owner_id": {"$exists": True},
            "research_id": {"$type": "string"},
        },
    )

    users = db[USERS_COLLECTION]
    users.create_index(
        [("provider", ASCENDING), ("google_sub", ASCENDING)],
        name="uniq_users_provider_google_sub",
        unique=True,
    )
    users.create_index(
        [("email", ASCENDING)],
        name="idx_users_email",
    )

    sessions = db[SESSIONS_COLLECTION]
    sessions.create_index(
        [("token_hash", ASCENDING)],
        name="uniq_sessions_token_hash",
        unique=True,
    )
    sessions.create_index(
        [("expires_at", ASCENDING)],
        name="ttl_sessions_expires_at",
        expireAfterSeconds=0,
    )
