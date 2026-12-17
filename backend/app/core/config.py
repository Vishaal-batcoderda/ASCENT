import os

SESSION_LIFETIME_HOURS = 72
ID_TOKEN_MAX_AGE_SECONDS = 300
ID_TOKEN_CLOCK_SKEW_SECONDS = 60


def get_google_client_id() -> str:
    client_id = os.getenv("GOOGLE_CLIENT_ID", "").strip()
    if not client_id:
        raise RuntimeError("GOOGLE_CLIENT_ID environment variable is not set.")
    return client_id


def get_cors_origins() -> list[str]:
    raw = os.getenv("CORS_ORIGINS", "http://localhost:5173")
    origins = [
        origin.strip().rstrip("/")
        for origin in raw.split(",")
        if origin.strip() and origin.strip() != "*"
    ]
    return origins or ["http://localhost:5173"]


def is_cookie_secure() -> bool:
    return os.getenv("COOKIE_SECURE", "false").strip().lower() in {"1", "true", "yes"}


def get_cookie_samesite() -> str:
    value = os.getenv("COOKIE_SAMESITE", "lax").strip().lower()
    if value not in {"lax", "strict", "none"}:
        return "lax"
    return value


def get_session_cookie_name() -> str:
    explicit = os.getenv("SESSION_COOKIE_NAME", "").strip()
    if explicit:
        return explicit
    return "__Host-ascent_session" if is_cookie_secure() else "ascent_session"
