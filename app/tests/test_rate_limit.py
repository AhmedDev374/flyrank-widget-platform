from app.config import get_settings


def test_rate_limiter_blocks_after_max_requests(client, created_widget):
    settings = get_settings()
    max_requests = settings.RATE_LIMIT_MAX_REQUESTS

    for _ in range(max_requests):
        resp = client.post(
            "/submissions",
            json={"widget_id": created_widget["id"], "data": {"email": "lead@example.com"}},
        )
        assert resp.status_code == 201

    # The next request from the same client should be rate limited.
    resp = client.post(
        "/submissions",
        json={"widget_id": created_widget["id"], "data": {"email": "lead@example.com"}},
    )
    assert resp.status_code == 429


def test_rate_limiter_is_scoped_per_widget(client, auth_headers, created_widget):
    settings = get_settings()
    max_requests = settings.RATE_LIMIT_MAX_REQUESTS

    # Exhaust the limit for the first widget.
    for _ in range(max_requests):
        resp = client.post(
            "/submissions",
            json={"widget_id": created_widget["id"], "data": {"email": "lead@example.com"}},
        )
        assert resp.status_code == 201

    # Create a second widget for the same tenant.
    second_widget = client.post(
        "/widgets",
        json={"name": "Second Widget", "active": True, "config": {"title": "Hi"}},
        headers=auth_headers,
    ).json()

    # Submissions to the second widget from the same IP are unaffected.
    resp = client.post(
        "/submissions",
        json={"widget_id": second_widget["id"], "data": {"email": "lead@example.com"}},
    )
    assert resp.status_code == 201
