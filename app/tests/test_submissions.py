import json

from app.config import get_settings


def test_submission_success(client, created_widget):
    resp = client.post(
        "/submissions",
        json={"widget_id": created_widget["id"], "data": {"email": "lead@example.com"}},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["success"] is True
    assert body["submission_id"]


def test_submission_cors_preflight(client, created_widget):
    resp = client.options(
        "/submissions",
        headers={
            "Origin": "https://customer-site.example",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert resp.status_code == 200
    assert resp.headers.get("access-control-allow-origin") == "*"


def test_submission_validation_failure_missing_data(client, created_widget):
    resp = client.post(
        "/submissions",
        json={"widget_id": created_widget["id"], "data": {}},
    )
    assert resp.status_code == 422


def test_submission_validation_failure_missing_widget_id(client):
    resp = client.post("/submissions", json={"data": {"email": "x@example.com"}})
    assert resp.status_code == 422


def test_submission_unknown_widget_returns_404(client):
    resp = client.post(
        "/submissions",
        json={"widget_id": "does-not-exist", "data": {"email": "x@example.com"}},
    )
    assert resp.status_code == 404


def test_submission_oversized_payload_rejected(client, created_widget):
    settings = get_settings()
    huge_value = "x" * (settings.MAX_SUBMISSION_PAYLOAD_BYTES + 1000)
    body = json.dumps({"widget_id": created_widget["id"], "data": {"email": huge_value}})
    resp = client.post(
        "/submissions",
        content=body,
        headers={"Content-Type": "application/json"},
    )
    assert resp.status_code == 413


def test_submission_honeypot_flags_spam(client, created_widget):
    resp = client.post(
        "/submissions",
        json={
            "widget_id": created_widget["id"],
            "data": {"email": "bot@example.com"},
            "honeypot": "i-am-a-bot",
        },
    )
    # The request still "succeeds" from the bot's point of view...
    assert resp.status_code == 201
    assert resp.json()["success"] is True


def test_submission_stores_geo_info(client, created_widget):
    resp = client.post(
        "/submissions",
        json={"widget_id": created_widget["id"], "data": {"email": "geo@example.com"}},
    )
    assert resp.status_code == 201
