# Agri API

FastAPI backend for the Kehsan farmer mobile app (Flutter → FastAPI → PostgreSQL/PostGIS).

Implements the mobile API contract from `API setup.docx`:
- `PATCH /auth/me` — partial farmer-profile update.
- `PUT /farmer_parcels/{id}` — full parcel update.
- `PATCH /farmer_parcels/{id}/hide` — soft delete.
- Plus registration/login, JWT refresh, parcel CRUD, and per-parcel agronomy
  records (analyses, costs, field observations, soil health), alerts, and
  alert preferences — built out around the existing `agri-api` database
  schema so the mobile app has a complete backend to build against.

## Stack

- **FastAPI** + **Pydantic v2** — routing, validation, OpenAPI/Swagger at `/docs`.
- **SQLAlchemy 2.0 (async)** + **asyncpg** — data access.
- **Alembic** — migrations (safe to run against the already-imported dump).
- **PyJWT** + **bcrypt** — auth.
- **PostgreSQL/PostGIS** — `agri-api` database (already imported).

## Project layout

```
app/
  core/       settings, logging, security (JWT/bcrypt), exceptions, middleware
  db/         async engine/session, declarative base, portable column types
  models/     SQLAlchemy models mapped onto the existing tables
  schemas/    Pydantic request/response models
  api/v1/     routers: auth, farmer_parcels, agronomy, alerts, health
  services/   business logic (ownership checks, partial-update semantics, etc.)
alembic/      migrations — 0001 adds the farmer-profile columns used by PATCH /auth/me
deploy/       systemd unit + nginx reverse-proxy example for the Ubuntu box
tests/        pytest + httpx, in-memory SQLite
```

## Local setup (Windows, this machine)

```powershell
cd c:\www\agri-api
python -m venv .venv
.venv\Scripts\pip install -r requirements-dev.txt
copy .env.example .env   # already done; edit if your local Postgres differs
```

`.env` is already configured for your local Postgres:
```
DATABASE_URL=postgresql+asyncpg://postgres:comsian11@localhost:5432/agri-api
```

Apply migrations (adds the profile columns `PATCH /auth/me` needs — safe to
run against the imported dump, it only adds what's missing):

```powershell
.venv\Scripts\python -m alembic upgrade head
```

Run the API:

```powershell
.venv\Scripts\python main.py
```

Host/port come from `.env` (`HOST`, `PORT` — default `0.0.0.0:9000`). To use
the uvicorn CLI directly instead: `.venv\Scripts\uvicorn app.main:app --reload --port %PORT%`

- Swagger UI: http://localhost:$PORT/docs
- Health: http://localhost:$PORT/health and /health/ready (checks the DB)

Run tests (self-contained, uses in-memory SQLite, no Postgres needed):

```powershell
.venv\Scripts\python -m pytest -q
```
19/19 passing.

## API surface

All protected routes require `Authorization: Bearer <jwt_token>`.

| Method | Path | Notes |
|---|---|---|
| POST | /auth/register | mobile + password (+ optional profile fields) |
| POST | /auth/login | `identifier` = mobile or email |
| POST | /auth/refresh | exchange refresh token |
| GET/PATCH | /auth/me | profile; PATCH is partial, matches docx spec exactly |
| GET/DELETE | /auth/me/photo | base64 photo, separate from PATCH /auth/me body size |
| POST | /auth/change-password | separate from PATCH /auth/me, as specified |
| GET/PATCH | /auth/me/alert-preferences | |
| GET/POST | /farmer_parcels | list (filters, pagination) / create |
| GET/PUT/PATCH/DELETE | /farmer_parcels/{id} | PUT = full replace, PATCH = partial |
| PATCH | /farmer_parcels/{id}/hide, /unhide | soft delete, as specified |
| GET/POST | /farmer_parcels/{id}/analyses, /costs, /observations, /soil | |
| GET | /farmer_parcels/{id}/costs/summary | totals by cost type |
| GET/PATCH/POST | /alerts | list, mark read, mark all read |

Errors are consistent JSON: `{"error": {"code", "message"}, "request_id"}`.
404 is returned (not 403) when a parcel exists but belongs to another farmer,
so the API never confirms another user's parcel id.

## Deploying to the Ubuntu staging box

Per the checklist in `API setup.docx`:

```bash
sudo mkdir -p /opt/agri-api && sudo chown $USER /opt/agri-api
git clone <repo> /opt/agri-api   # or rsync this folder
cd /opt/agri-api
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt

cat > .env <<'EOF'
DATABASE_URL=postgresql+asyncpg://<user>:<password>@localhost:5432/ssbacha1_agri_api
JWT_SECRET=<strong-random-secret>
ENVIRONMENT=production
CORS_ORIGINS=https://agri-api.ssbacha.net
EOF

.venv/bin/python -m alembic upgrade head   # adds profile columns if missing

sudo cp deploy/agri-api.service /etc/systemd/system/
sudo sed -i 's#/opt/agri-api#/opt/agri-api#' /etc/systemd/system/agri-api.service
sudo systemctl daemon-reload
sudo systemctl enable --now agri-api

# reverse proxy (see deploy/nginx.conf.example)
sudo cp deploy/nginx.conf.example /etc/nginx/sites-available/agri-api
sudo ln -s /etc/nginx/sites-available/agri-api /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
sudo certbot --nginx -d agri-api.ssbacha.net
```

Confirm: `curl https://agri-api.ssbacha.net/health/ready` returns `200` with
`{"status":"ok","database":"up"}`, then check `/docs`.

## Notes on the docx corrections

- `PATCH /auth/me` never accepts `current_password` — password changes go
  through `POST /auth/change-password`.
- `GET`/`PATCH /auth/me` return `has_profile_photo: bool`, never a photo URL;
  the photo itself is fetched separately from `GET /auth/me/photo`.
- `PUT /farmer_parcels/{id}` requires the full body (all main fields) and
  404s if the parcel isn't found or isn't owned by the caller.
