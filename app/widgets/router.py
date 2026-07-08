import hashlib
import json
import os

from fastapi import APIRouter, Depends, Request, Response, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.database import get_db
from app.models.user import User
from app.schemas.widget import (
    WidgetCreate,
    WidgetEmbedOut,
    WidgetOut,
    WidgetPublicConfig,
    WidgetUpdate,
)
from app.widgets.service import WidgetService

router = APIRouter(tags=["widgets"])


# ---------------------------------------------------------------------------
# Authenticated admin endpoints (tenant isolated)
# ---------------------------------------------------------------------------


@router.post("/widgets", response_model=WidgetOut, status_code=status.HTTP_201_CREATED)
def create_widget(
    payload: WidgetCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = WidgetService(db)
    widget = service.create(
        owner_id=current_user.id,
        name=payload.name,
        active=payload.active,
        config=payload.config,
    )
    return widget


@router.get("/widgets", response_model=list[WidgetOut])
def list_widgets(
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):
    service = WidgetService(db)
    return service.list_for_owner(current_user.id)


@router.get("/widgets/{widget_id}", response_model=WidgetOut)
def get_widget(
    widget_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = WidgetService(db)
    return service.get_owned_or_404(widget_id, current_user.id)


@router.put("/widgets/{widget_id}", response_model=WidgetOut)
def update_widget(
    widget_id: str,
    payload: WidgetUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = WidgetService(db)
    return service.update(
        widget_id=widget_id,
        owner_id=current_user.id,
        name=payload.name,
        active=payload.active,
        config=payload.config,
    )


@router.delete("/widgets/{widget_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_widget(
    widget_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = WidgetService(db)
    service.delete(widget_id, current_user.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/widgets/{widget_id}/embed", response_model=WidgetEmbedOut)
def get_embed_snippet(
    widget_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = WidgetService(db)
    widget = service.get_owned_or_404(widget_id, current_user.id)
    settings = service.settings
    return WidgetEmbedOut(
        widget_id=widget.id,
        embed_snippet=service.build_embed_snippet(widget.id),
        config_url=f"{settings.PUBLIC_BASE_URL}/widgets/{widget.id}/config",
        script_url=f"{settings.PUBLIC_BASE_URL}/widget.js?id={widget.id}",
    )


# ---------------------------------------------------------------------------
# Public config delivery endpoint (no auth) -- cached, ETag-enabled
# ---------------------------------------------------------------------------


@router.get("/widgets/{widget_id}/config", response_model=WidgetPublicConfig)
def get_public_config(widget_id: str, request: Request, response: Response, db: Session = Depends(get_db)):
    service = WidgetService(db)
    widget = service.get_public_widget_or_404(widget_id)
    public_config = service.build_public_config(widget)

    payload_bytes = json.dumps(public_config.model_dump(), sort_keys=True).encode()
    etag = hashlib.sha256(payload_bytes).hexdigest()[:16]

    response.headers["Cache-Control"] = "public, max-age=300"
    response.headers["ETag"] = etag
    response.headers["Access-Control-Allow-Origin"] = "*"

    if request.headers.get("if-none-match") == etag:
        response.status_code = status.HTTP_304_NOT_MODIFIED
        return Response(status_code=status.HTTP_304_NOT_MODIFIED, headers=dict(response.headers))

    return public_config


# ---------------------------------------------------------------------------
# Public embeddable script: GET /widget.js?id=WIDGET_ID
# ---------------------------------------------------------------------------

_STATIC_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "static")


@router.get("/widget.js")
def get_widget_js(response: Response):
    """
    Serves the static embeddable script. The script itself reads the `id`
    query parameter from its own <script> tag at runtime, fetches the
    widget's public config, and renders the popup/form.
    """
    response.headers["Cache-Control"] = "public, max-age=3600"
    response.headers["Access-Control-Allow-Origin"] = "*"
    return FileResponse(
        os.path.join(_STATIC_DIR, "widget.js"),
        media_type="application/javascript",
        headers=dict(response.headers),
    )
