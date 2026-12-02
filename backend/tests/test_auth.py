from conftest import csrf, register


def test_register_sets_httponly_cookies(client):
    res = register(client)
    cookies = res.headers.getlist("Set-Cookie")
    access = next(c for c in cookies if c.startswith("access_token_cookie="))
    assert "HttpOnly" in access
    assert any(c.startswith("csrf_access_token=") for c in cookies)
    assert "password" not in res.get_data(as_text=True)


def test_register_validates_input(client):
    assert (
        client.post("/api/auth/register", json={"email": "bad", "password": "x"}).status_code == 422
    )
    weak = client.post("/api/auth/register", json={"email": "a@b.co", "password": "12345678"})
    assert weak.status_code == 422


def test_duplicate_email(client):
    register(client)
    client.post("/api/auth/logout")
    res = client.post(
        "/api/auth/register", json={"email": "ANA@example.com", "password": "s3cure-pass"}
    )
    assert res.status_code == 409


def test_login_generic_error(client):
    register(client)
    res = client.post("/api/auth/login", json={"email": "ana@example.com", "password": "wrong-1"})
    assert res.status_code == 401
    assert res.get_json()["error"] == "Invalid email or password."


def test_me_and_logout(client):
    register(client)
    assert client.get("/api/auth/me").get_json()["user"]["email"] == "ana@example.com"
    client.post("/api/auth/logout")
    assert client.get("/api/auth/me").status_code == 401


def test_csrf_required_for_unsafe_requests(auth_client):
    res = auth_client.post("/api/conversations/ask", json={"question": "hi"})
    assert res.status_code == 401
    ok = auth_client.post(
        "/api/conversations/ask", json={"question": "hi"}, headers=csrf(auth_client)
    )
    assert ok.status_code == 200


def test_refresh(auth_client):
    refresh = auth_client.get_cookie("csrf_refresh_token")
    res = auth_client.post("/api/auth/refresh", headers={"X-CSRF-TOKEN": refresh.value})
    assert res.status_code == 200


def test_security_headers(client):
    res = client.get("/api/health")
    assert res.headers["X-Content-Type-Options"] == "nosniff"
    assert res.headers["X-Frame-Options"] == "DENY"
    assert res.get_json()["ai"] == "demo"
