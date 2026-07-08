"""
Safe side effects triggered after a successful submission: a confirmation
email or an outbound webhook. Both are best-effort -- any failure here must
NEVER cause the submission request itself to fail.
"""
import logging

import httpx

from app.config import get_settings

logger = logging.getLogger("app.notifications")


class NotificationError(Exception):
    pass


def send_confirmation_email(to_email: str, widget_name: str) -> bool:
    """Simulated email send. Returns True on 'success', raises on failure."""
    settings = get_settings()
    if settings.SMTP_SIMULATE_FAILURE:
        raise NotificationError("simulated SMTP failure")
    logger.info("Confirmation email sent to %s for widget '%s'", to_email, widget_name)
    return True


def send_webhook(webhook_url: str, payload: dict) -> bool:
    """Best-effort POST to a customer-configured webhook URL."""
    try:
        response = httpx.post(webhook_url, json=payload, timeout=3.0)
        response.raise_for_status()
        return True
    except httpx.HTTPError as exc:
        raise NotificationError(f"webhook delivery failed: {exc}") from exc


def attempt_side_effects(widget, submission_data: dict, submission_id: str) -> bool:
    """
    Attempts a confirmation email and/or webhook based on widget config.
    Always swallows exceptions -- returns whether the side effect succeeded,
    but never propagates errors to the caller.
    """
    settings = get_settings()
    if not settings.NOTIFICATIONS_ENABLED:
        return False

    config = widget.config or {}
    succeeded = False

    if config.get("send_confirmation_email") and submission_data.get("email"):
        try:
            send_confirmation_email(submission_data["email"], widget.name)
            succeeded = True
        except NotificationError as exc:
            logger.warning("Confirmation email failed (submission %s): %s", submission_id, exc)

    webhook_url = config.get("webhook_url")
    if webhook_url:
        try:
            send_webhook(
                webhook_url,
                {
                    "widget_id": widget.id,
                    "submission_id": submission_id,
                    "data": submission_data,
                },
            )
            succeeded = True
        except NotificationError as exc:
            logger.warning("Webhook delivery failed (submission %s): %s", submission_id, exc)

    return succeeded
