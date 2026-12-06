# pf-authentication

User authentication API built with **FastAPI**, **SQLAlchemy 2**, **Alembic** and **MariaDB**, running in Docker.

## Features

| Feature | Status | Notes |
|---|---|---|
| User registration | ✅ Done | `POST /users` — email format and password length (8–128) validated, duplicate email → `409` |
| Login | ✅ Done | `POST /auth/login` (OAuth2 password flow) returns a JWT access token |
| JWT authentication | ✅ Done | Every endpoint except registration, login and health check requires a valid token |
| Role-based authorization | ✅ Done | Admin-only and self-or-admin rules, last-admin protection |
| Logout | ❌ To do | |
| Email verification | ❌ To do | |

### What's done

- **Registration** — passwords hashed with **Argon2id** (random salt per password); the password hash is never returned by the API.
- **Login** — generic error message for wrong email *and* wrong password, plus a dummy hash check so response time does not reveal which emails are registered.
- **JWT** — HS256 tokens signed with `JWT_SECRET`, 30-minute expiry. The token only carries the user id: role and existence are read from the database on every request, so a demoted or deleted user loses access immediately.
- **Roles** — `ADMIN` / `DEFAULT`, validated through an enum. `401` without a valid token, `403` when the role is not enough.
- **Authorization rules** — listing, reading, deleting users and changing roles are admin-only; a user can update their own profile, an admin can update anyone's.
- **Last-admin protection** — demoting or deleting the only remaining admin is rejected with `409 Conflict`.
- **Current user** — `GET /users/me` returns the logged-in user's profile.

### What's missing

- [ ] **Password change** — move it out of `PATCH /users/{id}` into a dedicated endpoint that requires the current password
- [ ] **UTC timestamps in tokens** — use `datetime.now(timezone.utc)` for `iat`/`exp` (naive local time is read as UTC by PyJWT)
- [ ] **Logout** — JWTs are stateless, so logout needs server-side revocation (e.g. a token blocklist by `jti`) or short-lived access tokens + revocable refresh tokens
- [ ] **Email verification** — signed, expiring verification token sent by email; unverified users cannot log in
- [ ] **Concurrent last-admin check** — two admins demoting each other at the same time can both pass the check; lock the admin rows with `SELECT ... FOR UPDATE` (`with_for_update()`)
- [ ] **First admin bootstrap** — script to create the initial `ADMIN` user
- [ ] **Rate limiting** on registration and login
- [ ] **Automated tests** (pytest + FastAPI `TestClient`)
- [ ] **`.env.example`**

## API

| Method | Endpoint | Auth |
|---|---|---|
| `GET` | `/health` | public |
| `POST` | `/auth/login` | public (form data: `username` = email, `password`) |
| `POST` | `/users` | public |
| `GET` | `/users` | admin |
| `GET` | `/users/me` | logged in |
| `GET` | `/users/{id}` | admin |
| `PATCH` | `/users/{id}` | self or admin |
| `PATCH` | `/users/{id}/role` | admin (cannot demote the last admin) |
| `DELETE` | `/users/{id}` | admin (cannot delete the last admin) |

Interactive docs: <http://127.0.0.1:8000/docs> (use the **Authorize** button to log in).

## Getting started

Requirements: Docker Desktop.

1. Create a `.env` file in the project root:

   ```env
   MARIADB_USER=...
   MARIADB_PASSWORD=...
   MARIADB_DATABASE=...
   JWT_SECRET=...   # e.g. python -c "import secrets; print(secrets.token_urlsafe(64))"
   ```

2. Start the stack — database migrations run automatically on startup:

   ```bash
   docker compose up -d --build
   ```

The API listens on `127.0.0.1:8000`, MariaDB on `127.0.0.1:3307`.

### Database migrations

```bash
docker exec -w /app pf-authentication uv run alembic revision --autogenerate -m "description"
docker exec -w /app pf-authentication uv run alembic upgrade head
```

## Tech stack

Python 3.14 · FastAPI · SQLAlchemy 2 · Alembic · MariaDB 11 · Argon2 (argon2-cffi) · PyJWT · uv · Docker Compose
