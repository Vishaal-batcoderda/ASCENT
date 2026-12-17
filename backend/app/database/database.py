import os

from fastapi import HTTPException, Request
from pymongo import MongoClient

REPORTS_COLLECTION = "reports"
USERS_COLLECTION = "users"
SESSIONS_COLLECTION = "sessions"
DEFAULT_DB_NAME = "ascent"
SERVER_SELECTION_TIMEOUT_MS = 5000


def get_mongo_uri() -> str:
    uri = os.getenv("MONGODB_URI", "").strip()
    if not uri:
        raise RuntimeError("MONGODB_URI environment variable is not set.")
    return uri


def get_mongo_db_name() -> str:
    db_name = os.getenv("MONGODB_DB_NAME", "").strip()
    return db_name or DEFAULT_DB_NAME


def create_mongo_client() -> MongoClient:
    uri = get_mongo_uri()
    return MongoClient(
        uri,
        tz_aware=True,
        serverSelectionTimeoutMS=SERVER_SELECTION_TIMEOUT_MS,
        connectTimeoutMS=SERVER_SELECTION_TIMEOUT_MS,
        maxPoolSize=10,
    )


def _get_database(request: Request):
    db = getattr(request.app.state, "mongo_db", None)
    if db is None:
        raise HTTPException(
            status_code=503,
            detail="Database connection is not initialized.",
        )
    return db


def get_db(request: Request):
    return _get_database(request)[REPORTS_COLLECTION]


def get_users_collection(request: Request):
    return _get_database(request)[USERS_COLLECTION]


def get_sessions_collection(request: Request):
    return _get_database(request)[SESSIONS_COLLECTION]
