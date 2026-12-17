from fastapi import APIRouter, Depends, HTTPException, Request, Response

from app.core.config import (
    SESSION_LIFETIME_HOURS,
    get_cookie_samesite,
    get_session_cookie_name,
    is_cookie_secure,
)
from app.core.security import require_json_content_type, validate_trusted_origin
from app.database.database import get_sessions_collection, get_users_collection
from app.schemas.auth import GoogleAuthRequest, UserResponse
from app.services.auth_service import auth_service

router = APIRouter(
    prefix="/auth",
    tags=["Auth"],
)


def get_optional_user(
    request: Request,
    sessions_collection=Depends(get_sessions_collection),
    users_collection=Depends(get_users_collection),
) -> UserResponse | None:
    raw_token = request.cookies.get(get_session_cookie_name())
    if not raw_token:
        return None
    return auth_service.get_user_by_session_token(
        sessions_collection,
        users_collection,
        raw_token,
    )


def get_current_user(
    user: UserResponse | None = Depends(get_optional_user),
) -> UserResponse:
    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication required.",
        )
    return user


@router.post(
    "/google",
    response_model=UserResponse,
    dependencies=[Depends(validate_trusted_origin), Depends(require_json_content_type)],
)
def login_with_google(
    payload: GoogleAuthRequest,
    request: Request,
    response: Response,
    users_collection=Depends(get_users_collection),
    sessions_collection=Depends(get_sessions_collection),
):
    claims = auth_service.verify_google_id_token(payload.id_token)
    user_doc = auth_service.upsert_google_user(users_collection, claims)

    cookie_name = get_session_cookie_name()
    previous_token = request.cookies.get(cookie_name)
    raw_token, _ = auth_service.create_session(
        sessions_collection,
        user_doc["_id"],
        previous_token=previous_token,
    )

    response.set_cookie(
        key=cookie_name,
        value=raw_token,
        max_age=SESSION_LIFETIME_HOURS * 3600,
        path="/",
        httponly=True,
        secure=is_cookie_secure(),
        samesite=get_cookie_samesite(),
    )

    return UserResponse(
        id=str(user_doc["_id"]),
        email=user_doc["email"],
        name=user_doc.get("name"),
        picture=user_doc.get("picture"),
    )


@router.get("/me", response_model=UserResponse)
def get_me(current_user: UserResponse = Depends(get_current_user)):
    return current_user


@router.post(
    "/logout",
    dependencies=[Depends(validate_trusted_origin)],
)
def logout(
    request: Request,
    response: Response,
    sessions_collection=Depends(get_sessions_collection),
):
    cookie_name = get_session_cookie_name()
    raw_token = request.cookies.get(cookie_name)
    auth_service.revoke_session(sessions_collection, raw_token)

    response.delete_cookie(
        key=cookie_name,
        path="/",
        httponly=True,
        secure=is_cookie_secure(),
        samesite=get_cookie_samesite(),
    )
    return {"ok": True}
