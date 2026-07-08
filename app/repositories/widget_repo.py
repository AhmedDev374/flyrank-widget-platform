from typing import List, Optional

from sqlalchemy.orm import Session

from app.models.widget import Widget


class WidgetRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, owner_id: str, name: str, active: bool, config: dict) -> Widget:
        widget = Widget(owner_id=owner_id, name=name, active=active, config=config)
        self.db.add(widget)
        self.db.commit()
        self.db.refresh(widget)
        return widget

    def get_by_id(self, widget_id: str) -> Optional[Widget]:
        return self.db.get(Widget, widget_id)

    def get_by_id_for_owner(self, widget_id: str, owner_id: str) -> Optional[Widget]:
        return (
            self.db.query(Widget)
            .filter(Widget.id == widget_id, Widget.owner_id == owner_id)
            .first()
        )

    def list_for_owner(self, owner_id: str) -> List[Widget]:
        return self.db.query(Widget).filter(Widget.owner_id == owner_id).all()

    def update(self, widget: Widget, **fields) -> Widget:
        for key, value in fields.items():
            if value is not None:
                setattr(widget, key, value)
        self.db.commit()
        self.db.refresh(widget)
        return widget

    def delete(self, widget: Widget) -> None:
        self.db.delete(widget)
        self.db.commit()
