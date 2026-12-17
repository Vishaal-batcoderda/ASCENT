from urllib.parse import urlparse

from fastapi import HTTPException, Request

from app.core.config import get_cors_origins


def _extract_origin(url_value: str) -> str | None:
    parsed = urlparse(url_value.strip())
    if not parsed.scheme or not parsed.netloc:
        return None
    return f"{parsed.scheme.lower()}://{parsed.netloc.lower()}"


def validate_trusted_origin(request: Request) -> None:
    """Validate Origin / Referer / Sec-Fetch-Site on unsafe browser requests."""
    trusted_origins = {origin.lower() for origin in get_cors_origins()}

    sec_fetch_site = request.headers.get("sec-fetch-site", "").strip().lower()
    if sec_fetch_site == "cross-site":
        raise HTTPException(
            status_code=403,
            detail="Cross-site request blocked.",
        )

    origin = request.headers.get("origin")
    if origin is not None:
        normalized = _extract_origin(origin)
        if not normalized or normalized not in trusted_origins:
            raise HTTPException(
                status_code=403,
                detail="Untrusted request origin.",
            )
        return

    referer = request.headers.get("referer")
    if referer is not None:
        normalized = _extract_origin(referer)
        if not normalized or normalized not in trusted_origins:
            raise HTTPException(
                status_code=403,
                detail="Untrusted request referer.",
            )


def require_json_content_type(request: Request) -> None:
    content_type = request.headers.get("content-type", "")
    media_type = content_type.split(";")[0].strip().lower()
    if media_type != "application/json":
        raise HTTPException(
            status_code=415,
            detail="Content-Type must be application/json.",
        )
