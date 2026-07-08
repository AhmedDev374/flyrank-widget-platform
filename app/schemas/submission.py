from datetime import datetime
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field, field_validator


class SubmissionCreate(BaseModel):
    widget_id: str
    data: Dict[str, Any] = Field(default_factory=dict)
    # Honeypot value submitted by the (hopefully empty) hidden field.
    # Its actual field name is defined per-widget in config.honeypot_field,
    # but we also accept it nested inside `data` for simplicity.
    honeypot: Optional[str] = ""

    @field_validator("data")
    @classmethod
    def data_must_not_be_empty(cls, v):
        if not v or not isinstance(v, dict):
            raise ValueError("data must be a non-empty object")
        return v


class SubmissionOut(BaseModel):
    id: str
    widget_id: str
    data: Dict[str, Any]
    geo: Dict[str, Any]
    is_spam: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class SubmissionAck(BaseModel):
    """Response returned to the public submitter -- intentionally minimal."""

    success: bool
    message: str
    submission_id: Optional[str] = None
