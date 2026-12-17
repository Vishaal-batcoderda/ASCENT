from datetime import datetime, timedelta, timezone
import hashlib
import logging
import secrets

from bson import ObjectId
from fastapi import HTTPException
from google.auth.exceptions import GoogleAuthError
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token as google_id_token
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError, PyMongoError

from app.core.config import (
    ID_TOKEN_CLOCK_SKEW_SECONDS,
    ID_TOKEN_MAX_AGE_SECONDS,
    SESSION_LIFETIME_HOURS,
    get_google_client_id,
)
from app.schemas.auth import UserResponse

logger = logging.getLogger(__name__)

VALID_GOOGLE_ISSUERS = ("accounts.google.com", "https://accounts.google.com")


def hash_session_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


class AuthService:

    def verify_google_id_token(self, token: str) -> dict:
        client_id = get_google_client_id()
        try:
            claims = google_id_token.verify_oauth2_token(
                token,
                google_requests.Request(),
                client_id,
                clock_skew_in_seconds=ID_TOKEN_CLOCK_SKEW_SECONDS,
            )
        except (ValueError, GoogleAuthError):
            logger.warning("Google ID token verification failed.")
            raise HTTPException(
                status_code=401,
                detail="Invalid or expired Google credential.",
            ) from None

        if not isinstance(claims, dict):
            raise HTTPException(
                status_code=401,
                detail="Invalid Google credential payload.",
            )

        if claims.get("iss") not in VALID_GOOGLE_ISSUERS:
            raise HTTPException(
                status_code=401,
                detail="Invalid Google token issuer.",
            )

        sub = claims.get("sub")
        email = claims.get("email")
        if (
            not isinstance(sub, str)
            or not sub.strip()
            or not isinstance(email, str)
            or not email.strip()
            or claims.get("email_verified") is not True
        ):
            raise HTTPException(
                status_code=401,
                detail="Google account must have a verified email and valid subject.",
            )

        iat = claims.get("iat")
        now_ts = datetime.now(timezone.utc).timestamp()
        if (
            not isinstance(iat, (int, float))
            or isinstance(iat, bool)
            or (now_ts - float(iat)) > (ID_TOKEN_MAX_AGE_SECONDS + ID_TOKEN_CLOCK_SKEW_SECONDS)
            or float(iat) > (now_ts + ID_TOKEN_CLOCK_SKEW_SECONDS)
        ):
            raise HTTPException(
                status_code=401,
                detail="Google credential is too old. Please sign in again.",
            )

        return claims

    def upsert_google_user(self, users_collection, claims: dict) -> dict:
        now = datetime.now(timezone.utc)
        query = {"provider": "google", "google_sub": claims["sub"]}
        profile_fields = {
            "email": claims["email"],
            "name": claims.get("name"),
            "picture": claims.get("picture"),
            "last_login_at": now,
        }
        update = {
            "$set": profile_fields,
            "$setOnInsert": {
                "provider": "google",
                "google_sub": claims["sub"],
                "created_at": now,
            },
        }

        try:
            user_doc = users_collection.find_one_and_update(
                query,
                update,
                upsert=True,
                return_document=ReturnDocument.AFTER,
            )
        except DuplicateKeyError:
            try:
                user_doc = users_collection.find_one_and_update(
                    query,
                    {"$set": profile_fields},
                    return_document=ReturnDocument.AFTER,
                )
            except PyMongoError:
                raise HTTPException(
                    status_code=500,
                    detail="Failed to update user account.",
                ) from None
        except PyMongoError:
            raise HTTPException(
                status_code=500,
                detail="Failed to persist user account.",
            ) from None

        if not user_doc:
            raise HTTPException(
                status_code=500,
                detail="Failed to load user account.",
            )

        return user_doc

    def create_session(
        self,
        sessions_collection,
        user_id: ObjectId,
        previous_token: str | None = None,
    ) -> tuple[str, datetime]:
        if previous_token:
            self.revoke_session(sessions_collection, previous_token)

        raw_token = secrets.token_urlsafe(32)
        token_hash = hash_session_token(raw_token)
        now = datetime.now(timezone.utc)
        expires_at = now + timedelta(hours=SESSION_LIFETIME_HOURS)

        try:
            sessions_collection.insert_one(
                {
                    "token_hash": token_hash,
                    "user_id": user_id,
                    "created_at": now,
                    "expires_at": expires_at,
                }
            )
        except PyMongoError:
            raise HTTPException(
                status_code=500,
                detail="Failed to create session.",
            ) from None

        return raw_token, expires_at

    def get_user_by_session_token(
        self,
        sessions_collection,
        users_collection,
        raw_token: str,
    ) -> UserResponse | None:
        if not raw_token or not isinstance(raw_token, str):
            return None

        token_hash = hash_session_token(raw_token)

        try:
            session_doc = sessions_collection.find_one({"token_hash": token_hash})
        except PyMongoError:
            raise HTTPException(
                status_code=500,
                detail="Failed to validate session.",
            ) from None

        if not session_doc:
            return None

        expires_at = session_doc.get("expires_at")
        if not isinstance(expires_at, datetime) or _ensure_utc(expires_at) <= datetime.now(timezone.utc):
            try:
                sessions_collection.delete_one({"_id": session_doc["_id"]})
            except PyMongoError:
                pass
            return None

        try:
            user_doc = users_collection.find_one({"_id": session_doc["user_id"]})
        except PyMongoError:
            raise HTTPException(
                status_code=500,
                detail="Failed to load authenticated user.",
            ) from None

        if not user_doc:
            return None

        return UserResponse(
            id=str(user_doc["_id"]),
            email=user_doc["email"],
            name=user_doc.get("name"),
            picture=user_doc.get("picture"),
        )

    def revoke_session(self, sessions_collection, raw_token: str | None) -> None:
        if not raw_token or not isinstance(raw_token, str):
            return
        try:
            sessions_collection.delete_one({"token_hash": hash_session_token(raw_token)})
        except PyMongoError:
            raise HTTPException(
                status_code=500,
                detail="Failed to revoke session.",
            ) from None


auth_service = AuthService()
