from typing import List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.submission import Submission
from app.models.widget import Widget


class SubmissionRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        widget_id: str,
        data: dict,
        ip_address: Optional[str],
        geo: dict,
        is_spam: bool,
        spam_score: float,
    ) -> Submission:
        submission = Submission(
            widget_id=widget_id,
            data=data,
            ip_address=ip_address,
            geo=geo,
            is_spam=is_spam,
            spam_score=spam_score,
        )
        self.db.add(submission)
        self.db.commit()
        self.db.refresh(submission)
        return submission

    def mark_notification_result(self, submission: Submission, succeeded: bool) -> Submission:
        submission.notification_attempted = True
        submission.notification_succeeded = succeeded
        self.db.commit()
        self.db.refresh(submission)
        return submission

    def list_for_widget(self, widget_id: str) -> List[Submission]:
        return (
            self.db.query(Submission)
            .filter(Submission.widget_id == widget_id)
            .order_by(Submission.created_at.desc())
            .all()
        )

    def count_for_widget(self, widget_id: str) -> int:
        return self.db.query(Submission).filter(Submission.widget_id == widget_id).count()

    def count_for_owner(self, owner_id: str) -> int:
        return (
            self.db.query(Submission)
            .join(Widget, Widget.id == Submission.widget_id)
            .filter(Widget.owner_id == owner_id)
            .count()
        )

    def counts_per_widget_for_owner(self, owner_id: str):
        return (
            self.db.query(Widget.id, Widget.name, func.count(Submission.id))
            .outerjoin(Submission, Submission.widget_id == Widget.id)
            .filter(Widget.owner_id == owner_id)
            .group_by(Widget.id, Widget.name)
            .all()
        )

    def recent_for_owner(self, owner_id: str, limit: int = 20):
        return (
            self.db.query(Submission, Widget.name)
            .join(Widget, Widget.id == Submission.widget_id)
            .filter(Widget.owner_id == owner_id)
            .order_by(Submission.created_at.desc())
            .limit(limit)
            .all()
        )

    def geo_country_breakdown_for_owner(self, owner_id: str):
        rows = (
            self.db.query(Submission.geo)
            .join(Widget, Widget.id == Submission.widget_id)
            .filter(Widget.owner_id == owner_id)
            .all()
        )
        breakdown: dict[str, int] = {}
        for (geo,) in rows:
            country = (geo or {}).get("country", "Unknown")
            breakdown[country] = breakdown.get(country, 0) + 1
        return breakdown
