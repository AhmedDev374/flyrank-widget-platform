def test_register_new_user(client):
    resp = client.post(
        "/auth/register", json={"email": "new@example.com", "password": "supersecret123"}
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["email"] == "new@example.com"
    assert "id" in body


def test_register_duplicate_email_rejected(client, registered_user):
    resp = client.post(
        "/auth/register",
        json={"email": registered_user["email"], "password": "anotherpassword1"},
    )
    assert resp.status_code == 409


def test_login_success_returns_token(client, registered_user):
    resp = client.post(
        "/auth/login",
        json={"email": registered_user["email"], "password": registered_user["password"]},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]


def test_login_wrong_password_rejected(client, registered_user):
    resp = client.post(
        "/auth/login",
        json={"email": registered_user["email"], "password": "wrongpassword"},
    )
    assert resp.status_code == 401


def test_protected_endpoint_requires_token(client):
    resp = client.get("/widgets")
    assert resp.status_code == 401


def test_protected_endpoint_rejects_invalid_token(client):
    resp = client.get("/widgets", headers={"Authorization": "Bearer not-a-real-token"})
    assert resp.status_code == 401
