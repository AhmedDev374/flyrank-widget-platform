from datetime import datetime
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class WidgetConfig(BaseModel):
    """Free-form config describing how the widget renders and behaves."""

    title: str = "Sign up"
    description: str = "Join our newsletter"
    submit_label: str = "Submit"
    primary_color: str = "#4f46e5"
    fields: list[str] = Field(default_factory=lambda: ["email"])
    honeypot_field: str = "hp_website"
    webhook_url: Optional[str] = None
    send_confirmation_email: bool = False

    model_config = {"extra": "allow"}


class WidgetCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    active: bool = True
    config: WidgetConfig = Field(default_factory=WidgetConfig)


class WidgetUpdate(BaseModel):
    name: Optional[str] = None
    active: Optional[bool] = None
    config: Optional[WidgetConfig] = None


class WidgetOut(BaseModel):
    id: str
    owner_id: str
    name: str
    active: bool
    config: Dict[str, Any]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class WidgetEmbedOut(BaseModel):
    widget_id: str
    embed_snippet: str
    config_url: str
    script_url: str


class WidgetPublicConfig(BaseModel):
    """Small public payload served by GET /widgets/{id}/config."""

    id: str
    title: str
    description: str
    submit_label: str
    primary_color: str
    fields: list[str]
    honeypot_field: str
    submit_url: str
    active: bool
