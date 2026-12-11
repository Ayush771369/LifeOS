# LifeOS

A reliable, local-first personal productivity and life-management application for managing daily tasks, projects, and learning activities.

## Tech Stack

- **Backend**: Python 3.13, FastAPI, SQLAlchemy 2.0, Pydantic v2, SQLite
- **Frontend**: React 19, Vite, TypeScript, Tailwind CSS v4 (`@tailwindcss/vite`)

## Backend Setup

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
copy .env.example .env
```

### Run the API Server

```powershell
uvicorn app.main:create_app --factory --reload --host 127.0.0.1 --port 8000
```

Health check: `GET http://127.0.0.1:8000/api/v1/health`

### Run Backend Tests

```powershell
backend\.venv\Scripts\python.exe -m pytest backend -v
```

## Frontend Setup

```powershell
cd frontend
npm install
npm run dev
```

Vite serves the frontend at `http://127.0.0.1:5173` and proxies `/api` requests to `http://127.0.0.1:8000`.

### Run Frontend Tests & Build

```powershell
npm --prefix frontend run test
npm --prefix frontend run build
```

## Database & Schema Note

LifeOS initializes SQLite tables using `Base.metadata.create_all` and tracks a schema version via `PRAGMA user_version`. Because `create_all` does not modify existing tables, any future schema changes to existing tables during development will require backing up or recreating the local database file (`backend/data/lifeos.db`) rather than silently modifying or deleting existing data.
