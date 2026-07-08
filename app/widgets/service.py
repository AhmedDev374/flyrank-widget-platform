from typing import List, Optional

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.widget import Widget
from app.repositories.widget_repo import WidgetRepository
from app.schemas.widget import WidgetConfig, WidgetPublicConfig


class WidgetService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = WidgetRepository(db)
        self.settings = get_settings()

    def create(self, owner_id: str, name: str, active: bool, config: WidgetConfig) -> Widget:
        return self.repo.create(owner_id, name, active, config.model_dump())

    def list_for_owner(self, owner_id: str) -> List[Widget]:
        return self.repo.list_for_owner(owner_id)

    def get_owned_or_404(self, widget_id: str, owner_id: str) -> Widget:
        widget = self.repo.get_by_id_for_owner(widget_id, owner_id)
        if widget is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Widget not found")
        return widget

    def update(
        self,
        widget_id: str,
        owner_id: str,
        name: Optional[str],
        active: Optional[bool],
        config: Optional[WidgetConfig],
    ) -> Widget:
        widget = self.get_owned_or_404(widget_id, owner_id)
        return self.repo.update(
            widget,
            name=name,
            active=active,
            config=config.model_dump() if config is not None else None,
        )

    def delete(self, widget_id: str, owner_id: str) -> None:
        widget = self.get_owned_or_404(widget_id, owner_id)
        self.repo.delete(widget)

    def build_embed_snippet(self, widget_id: str) -> str:
        script_url = f"{self.settings.PUBLIC_BASE_URL}/widget.js?id={widget_id}"
        return f'<script src="{script_url}"></script>'

    def get_public_widget_or_404(self, widget_id: str) -> Widget:
        widget = self.repo.get_by_id(widget_id)
        if widget is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Widget not found")
        return widget

    def build_public_config(self, widget: Widget) -> WidgetPublicConfig:
        cfg = widget.config or {}
        return WidgetPublicConfig(
            id=widget.id,
            title=cfg.get("title", "Sign up"),
            description=cfg.get("description", ""),
            submit_label=cfg.get("submit_label", "Submit"),
            primary_color=cfg.get("primary_color", "#4f46e5"),
            fields=cfg.get("fields", ["email"]),
            honeypot_field=cfg.get("honeypot_field", "hp_website"),
            submit_url=f"{self.settings.PUBLIC_BASE_URL}/submissions",
            active=widget.active,
        )
