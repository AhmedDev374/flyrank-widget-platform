def test_public_config_endpoint_returns_config(client, created_widget):
    resp = client.get(f"/widgets/{created_widget['id']}/config")
    assert resp.status_code == 200
    body = resp.json()
    assert body["id"] == created_widget["id"]
    assert body["title"] == "Join our newsletter"
    assert "submit_url" in body


def test_public_config_has_cache_headers_and_etag(client, created_widget):
    resp = client.get(f"/widgets/{created_widget['id']}/config")
    assert resp.status_code == 200
    assert "Cache-Control" in resp.headers
    assert "max-age" in resp.headers["Cache-Control"]
    assert "ETag" in resp.headers
    assert resp.headers["ETag"]


def test_public_config_is_cors_enabled(client, created_widget):
    resp = client.get(f"/widgets/{created_widget['id']}/config")
    assert resp.headers.get("access-control-allow-origin") == "*"


def test_public_config_not_found_for_unknown_widget(client):
    resp = client.get("/widgets/unknown-widget-id/config")
    assert resp.status_code == 404


def test_public_config_conditional_request_returns_304(client, created_widget):
    first = client.get(f"/widgets/{created_widget['id']}/config")
    etag = first.headers["ETag"]
    second = client.get(
        f"/widgets/{created_widget['id']}/config", headers={"If-None-Match": etag}
    )
    assert second.status_code == 304


def test_widget_js_is_served(client):
    resp = client.get("/widget.js")
    assert resp.status_code == 200
    assert "text/javascript" in resp.headers["content-type"] or "javascript" in resp.headers["content-type"]
