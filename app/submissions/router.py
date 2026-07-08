import json

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.middleware.rate_limit import enforce_rate_limit, get_client_ip
from app.schemas.submission import SubmissionAck, SubmissionCreate
from app.submissions.service import SubmissionService

router = APIRouter(tags=["submissions"])


@router.post("/submissions", response_model=SubmissionAck, status_code=status.HTTP_201_CREATED)
async def create_submission(request: Request, response: Response, db: Session = Depends(get_db)):
    settings = get_settings()

    # --- Oversized payload rejection -------------------------------------
    content_length = request.headers.get("content-length")
    if content_length and int(content_length) > settings.MAX_SUBMISSION_PAYLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Submission payload is too large",
        )

    raw_body = await request.body()
    if len(raw_body) > settings.MAX_SUBMISSION_PAYLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Submission payload is too large",
        )

    # --- Parse & validate ---------------------------------------------------
    try:
        parsed = json.loads(raw_body or b"{}")
        payload = SubmissionCreate.model_validate(parsed)
    except (json.JSONDecodeError, ValidationError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid submission payload: {exc}",
        )

    # --- Rate limiting (per IP + widget) ------------------------------------
    enforce_rate_limit(request, payload.widget_id)

    # --- CORS header for the public endpoint --------------------------------
    response.headers["Access-Control-Allow-Origin"] = "*"

    service = SubmissionService(db)
    ip_address = get_client_ip(request)
    submission = service.submit(
        widget_id=payload.widget_id,
        data=payload.data,
        honeypot_value=payload.honeypot or "",
        ip_address=ip_address,
    )

    return SubmissionAck(
        success=True,
        message="Submission received. Thank you!",
        submission_id=submission.id,
    )


@router.options("/submissions")
async def submissions_preflight(response: Response):
    """Explicit CORS preflight handler (also handled globally by CORSMiddleware)."""
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Methods"] = "POST, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    return Response(status_code=status.HTTP_200_OK)
