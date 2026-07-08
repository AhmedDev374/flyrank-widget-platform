from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.database import get_db
from app.models.user import User
from app.repositories.submission_repo import SubmissionRepository
from app.repositories.widget_repo import WidgetRepository
from app.schemas.dashboard import DashboardOut, RecentSubmission, WidgetSubmissionCount

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("", response_model=DashboardOut)
def get_dashboard(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    submission_repo = SubmissionRepository(db)
    widget_repo = WidgetRepository(db)

    total_submissions = submission_repo.count_for_owner(current_user.id)
    widgets = widget_repo.list_for_owner(current_user.id)

    per_widget_rows = submission_repo.counts_per_widget_for_owner(current_user.id)
    submissions_per_widget = [
        WidgetSubmissionCount(widget_id=w_id, widget_name=w_name, submission_count=count)
        for w_id, w_name, count in per_widget_rows
    ]

    recent_rows = submission_repo.recent_for_owner(current_user.id, limit=20)
    recent_submissions = [
        RecentSubmission(
            id=sub.id,
            widget_id=sub.widget_id,
            widget_name=widget_name,
            data=sub.data,
            geo=sub.geo,
            is_spam=sub.is_spam,
            created_at=sub.created_at,
        )
        for sub, widget_name in recent_rows
    ]

    geo_breakdown = submission_repo.geo_country_breakdown_for_owner(current_user.id)

    return DashboardOut(
        total_submissions=total_submissions,
        total_widgets=len(widgets),
        submissions_per_widget=submissions_per_widget,
        recent_submissions=recent_submissions,
        geo_country_breakdown=geo_breakdown,
    )
