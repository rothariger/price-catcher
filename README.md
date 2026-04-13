# Price Catcher

Application for tracking product prices, syncing supermarket data, and managing price alerts.

## Stack

- **Backend:** Django 5 + Django REST Framework + Django Q
- **Database:** SQL Server (`mssql-django`)
- **Frontend:** Vue 3 + Vite + Pinia + Vue Router
- **Infrastructure:** Docker Compose + Nginx
- **Scraping / automation:** Playwright

## Project structure

| Path | Description |
| --- | --- |
| `apps/` | Django apps (`users`, `catalog`, `prices`, `alerts`, `scrapers`) |
| `config/` | Global Django configuration |
| `frontend/` | Vue frontend |
| `docker/` | Container helper scripts |
| `nginx/` | Reverse proxy configuration |
| `requirements/` | Python dependencies |
| `tests/` | Backend tests |

## Requirements

- Python with a virtual environment
- Node.js 20+
- A SQL Server instance reachable from your environment

Or alternatively:

- Docker Desktop / Docker Engine with Compose v2

## Environment variables

Two templates are included:

- `.env.example` for local development
- `.env.docker.example` for Docker

Copy the appropriate one to `.env` and fill in your real values:

```powershell
Copy-Item .env.example .env
```

Important fields:

- `SECRET_KEY`
- `DB_NAME`
- `DB_USER`
- `DB_PASSWORD`
- `DB_HOST`
- `DB_PORT`
- `CORS_ALLOWED_ORIGINS`
- `RESEND_API_KEY`
- `EMAIL_FROM`
- `FRONTEND_URL`

## Local development

### Backend

```powershell
python -m venv venv
.\venv\Scripts\pip install -r requirements\base.txt
.\venv\Scripts\python manage.py migrate
.\venv\Scripts\python manage.py runserver
```

### Frontend

```powershell
cd frontend
npm install
npm run dev
```

### Quick start script

The project includes `run.ps1` to start backend + frontend in development mode:

```powershell
.\run.ps1
```

Useful options:

```powershell
.\run.ps1 -SkipMigrations
.\run.ps1 -BackendOnly
.\run.ps1 -FrontendOnly
.\run.ps1 -Sync
.\run.ps1 -Sync -Super mercadona
```

## Docker

Development with hot reload:

```powershell
Copy-Item .env.docker.example .env
docker compose up
```

- Backend: `http://localhost:8000`
- Frontend: `http://localhost:5173`

Full local production-style build:

```powershell
docker compose build
docker compose up -d
```

- Public app: `http://localhost`
- Django admin: `http://localhost/admin/`

## API

Main routes:

- `/api/auth/`
- `/api/`
- `/api/alerts/`
- `/admin/`

## Tests

### Backend

```powershell
.\venv\Scripts\python -m pytest -q
```

### Frontend

```powershell
cd frontend
npm run build
npm run test:unit
```

## Notes

- The `.env` file is ignored by Git and must not be committed.
- `frontend/node_modules`, `frontend/dist`, and `db.sqlite3` are also ignored.
- The backend uses an external SQL Server instance, so review `DB_HOST` before starting the app.
