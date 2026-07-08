from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.submission import Submission
from app.models.widget import Widget
from app.repositories.submission_repo import SubmissionRepository
from app.repositories.widget_repo import WidgetRepository
from app.services.geo import GeoEnrichmentService
from app.services.notifications import attempt_side_effects
from app.services.spam import evaluate_submission


class SubmissionService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = SubmissionRepository(db)
        self.widget_repo = WidgetRepository(db)
        self.geo_service = GeoEnrichmentService()

    def get_active_widget_or_404(self, widget_id: str) -> Widget:
        widget = self.widget_repo.get_by_id(widget_id)
        if widget is None or not widget.active:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Widget not found or inactive"
            )
        return widget

    def submit(
        self,
        widget_id: str,
        data: dict,
        honeypot_value: str,
        ip_address: Optional[str],
    ) -> Submission:
        widget = self.get_active_widget_or_404(widget_id)

        spam_result = evaluate_submission(data, honeypot_value)
        geo = self.geo_service.enrich(ip_address)

        submission = self.repo.create(
            widget_id=widget.id,
            data=data,
            ip_address=ip_address,
            geo=geo,
            is_spam=spam_result.is_spam,
            spam_score=spam_result.score,
        )

        # Safe side effects: never let a notification failure fail the request.
        if not spam_result.is_spam:
            try:
                succeeded = attempt_side_effects(widget, data, submission.id)
                self.repo.mark_notification_result(submission, succeeded)
            except Exception:
                # Absolute last-resort guard -- side effects must never bubble up.
                self.repo.mark_notification_result(submission, False)

        return submission
