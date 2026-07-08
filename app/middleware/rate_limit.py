"""
Rate limiting dependency for the public submission endpoint.

Applied per (client IP, widget_id) pair as required by the spec: a burst of
submissions to one widget from one IP is throttled without affecting other
widgets or other clients.
"""
from fastapi import HTTPException, Request, status

from app.services.rate_limiter import get_rate_limiter


def get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client:
        return request.client.host
    return "unknown"


def enforce_rate_limit(request: Request, widget_id: str) -> None:
    limiter = get_rate_limiter()
    ip = get_client_ip(request)
    if not limiter.check(ip, widget_id):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many submissions for this widget. Please try again later.",
        )
