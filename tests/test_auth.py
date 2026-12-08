from tests.conftest import login, register


def test_login_wrong_password_returns_401(client):
    register(client, "a@example.com")
    r = client.post("/auth/login", data={"username": "a@example.com", "password": "sbagliata1"})
    assert r.status_code == 401


def test_logout_revokes_token(client, user):
    _, headers = user
    assert client.get("/users/me", headers=headers).status_code == 200
    assert client.post("/auth/logout", headers=headers).status_code == 204
    assert client.get("/users/me", headers=headers).status_code == 401


def test_logout_all(client, user):
    _, phone = user
    pc = login(client, "user@example.com")
    assert client.get("/users/me", headers=phone).status_code == 200
    assert client.get("/users/me", headers=pc).status_code == 200
    assert client.post("/auth/logout-all", headers=phone).status_code == 204
    assert client.get("/users/me", headers=phone).status_code == 401
    assert client.get("/users/me", headers=pc).status_code == 401
