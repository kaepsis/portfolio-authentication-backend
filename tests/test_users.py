from tests.conftest import PASSWORD, login


def test_duplicate_email_returns_409(client, user):
    r = client.post("/users", json={"email": "user@example.com", "password": "altrapass1"})
    assert r.status_code == 409


def test_register_invalid_email_returns_422(client):
    r = client.post("/users", json={"email": "invalid-email", "password": PASSWORD})
    assert r.status_code == 422


def test_register_short_password_returns_422(client):
    r = client.post("/users", json={"email": "user@example.com", "password": "passwd"})
    assert r.status_code == 422


def test_default_user_cannot_list_users(client, user):
    _, headers = user
    assert client.get("/users", headers=headers).status_code == 403


def test_cannot_demote_last_admin(client, admin):
    admin_id, headers = admin
    r = client.patch(f"/users/{admin_id}/role", json={"role": "DEFAULT"}, headers=headers)
    assert r.status_code == 409


def test_password_change_requires_current_password(client, user):
    uid, headers = user
    r = client.patch(
        f"/users/{uid}/password",
        headers=headers,
        json={"current_password": "sbagliata1", "password": "nuovapass1"},
    )
    assert r.status_code == 403


def test_admin_cannot_change_other_users_display_name(client, admin, user):
    user_id, _ = user
    _, admin_headers = admin
    r = client.patch(f"/users/{user_id}", json={"display_name": "hacked"}, headers=admin_headers)
    assert r.status_code == 403


def test_admin_deletes_a_user(client, admin, user):
    _, admin_headers = admin
    user_id, user_headers = user
    assert client.delete(f"/users/{user_id}", headers=admin_headers).status_code == 204
    assert client.get("/users/me", headers=user_headers).status_code == 401
    r = client.post("/auth/login", data={"username": "user@example.com", "password": PASSWORD})
    assert r.status_code == 401


def test_password_change_invalidates_old_tokens(client, user):
    uid, old_headers = user
    r = client.patch(
        f"/users/{uid}/password",
        headers=old_headers,
        json={"current_password": PASSWORD, "password": "nuovapass1"},
    )
    assert r.status_code == 200
    assert client.get("/users/me", headers=old_headers).status_code == 401
    new_headers = login(client, "user@example.com", "nuovapass1")
    assert client.get("/users/me", headers=new_headers).status_code == 200
