def test_create_widget(client, auth_headers):
    resp = client.post(
        "/widgets",
        json={"name": "My Widget", "active": True, "config": {"title": "Hello"}},
        headers=auth_headers,
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["name"] == "My Widget"
    assert body["config"]["title"] == "Hello"


def test_list_widgets(client, auth_headers, created_widget):
    resp = client.get("/widgets", headers=auth_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert len(body) == 1
    assert body[0]["id"] == created_widget["id"]


def test_get_single_widget(client, auth_headers, created_widget):
    resp = client.get(f"/widgets/{created_widget['id']}", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["id"] == created_widget["id"]


def test_get_widget_not_found(client, auth_headers):
    resp = client.get("/widgets/does-not-exist", headers=auth_headers)
    assert resp.status_code == 404


def test_update_widget(client, auth_headers, created_widget):
    resp = client.put(
        f"/widgets/{created_widget['id']}",
        json={"name": "Renamed Widget"},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["name"] == "Renamed Widget"


def test_delete_widget(client, auth_headers, created_widget):
    resp = client.delete(f"/widgets/{created_widget['id']}", headers=auth_headers)
    assert resp.status_code == 204

    resp = client.get(f"/widgets/{created_widget['id']}", headers=auth_headers)
    assert resp.status_code == 404


def test_embed_snippet_generation(client, auth_headers, created_widget):
    resp = client.get(f"/widgets/{created_widget['id']}/embed", headers=auth_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert created_widget["id"] in body["embed_snippet"]
    assert body["embed_snippet"].startswith("<script")
    assert "widget.js" in body["script_url"]


def test_tenant_isolation_blocks_other_users_widgets(client, auth_headers, created_widget):
    # Register + login as a second, unrelated user.
    client.post("/auth/register", json={"email": "intruder@example.com", "password": "password123"})
    login_resp = client.post(
        "/auth/login", json={"email": "intruder@example.com", "password": "password123"}
    )
    intruder_headers = {"Authorization": f"Bearer {login_resp.json()['access_token']}"}

    # The intruder cannot see, update, or delete the first user's widget.
    resp = client.get(f"/widgets/{created_widget['id']}", headers=intruder_headers)
    assert resp.status_code == 404

    resp = client.put(
        f"/widgets/{created_widget['id']}", json={"name": "Hijacked"}, headers=intruder_headers
    )
    assert resp.status_code == 404

    resp = client.delete(f"/widgets/{created_widget['id']}", headers=intruder_headers)
    assert resp.status_code == 404

    # The intruder's widget list is empty -- they don't see the other tenant's widgets.
    resp = client.get("/widgets", headers=intruder_headers)
    assert resp.status_code == 200
    assert resp.json() == []
