# HabitFlow – Smart Habit & Productivity Tracker

HabitFlow is a cross-platform habit tracking and personal productivity web application (PWA) built with Django REST Framework, PostgreSQL, Redis/Celery, and React + TypeScript.

## Project Structure

- `backend/` — Modular Django 5 + DRF backend (`config/`, `apps/`, `common/`, `tests/`)
- `frontend/` — React + TypeScript + Vite + Tailwind CSS PWA
- `infrastructure/` — Dockerfiles and Nginx configuration
- `HabitFlow_PRD.md` & `HabitFlow_TRD.md` — Product and Technical Requirements Documents

## Quick Start (Local Development)

### Backend
```powershell
copy .env.example .env
backend\.venv\Scripts\python.exe backend\manage.py migrate
backend\.venv\Scripts\python.exe backend\manage.py runserver
```

### Backend Tests
```powershell
cd backend
.\.venv\Scripts\pytest.exe
```

### Frontend (requires Node.js 20+)
```powershell
cd frontend
npm install
npm run dev
```

### Docker Compose (Full Stack)
```powershell
docker compose up --build
```
