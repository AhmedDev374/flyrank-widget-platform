from datetime import datetime
from typing import Any, Dict, List

from pydantic import BaseModel


class WidgetSubmissionCount(BaseModel):
    widget_id: str
    widget_name: str
    submission_count: int


class RecentSubmission(BaseModel):
    id: str
    widget_id: str
    widget_name: str
    data: Dict[str, Any]
    geo: Dict[str, Any]
    is_spam: bool
    created_at: datetime


class DashboardOut(BaseModel):
    total_submissions: int
    total_widgets: int
    submissions_per_widget: List[WidgetSubmissionCount]
    recent_submissions: List[RecentSubmission]
    geo_country_breakdown: Dict[str, int]
