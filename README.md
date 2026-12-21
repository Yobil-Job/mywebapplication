# SiteSense AI

AI-powered construction project management platform for tracking project baselines, progress, documents, and risks.

## Overview

SiteSense brings construction teams, project documents, and progress reporting into one workspace. AI-assisted extraction turns uploaded project documents into structured information for review and baseline planning.

## Features

- Project and team management with role-based access
- Document upload and AI-assisted extraction
- Baseline review, work breakdown structures, and milestones
- Progress reporting with site photos and videos
- Risk assessment, dashboards, and project analytics
- Project chat and AI assistant

## Architecture

| Layer | Technology |
| --- | --- |
| Frontend | React, TypeScript, Vite, Tailwind CSS |
| Backend | Python, FastAPI, SQLAlchemy, Alembic |
| Database | SQLite for local development; PostgreSQL for production |
| AI | OpenAI-compatible model API |
| Media | Cloudinary with local storage fallback |
| Authentication | JWT and password hashing |

## Getting started

### Backend

From the repository root:

```bash
cd Backend
python -m venv .venv
# Activate the virtual environment for your operating system.
pip install -r requirements.txt
```

Create a local `.env` in `Backend` with your own values:

```env
DATABASE_URL=sqlite+aiosqlite:///./sitesense.db
JWT_SECRET_KEY=replace-with-a-random-secret
OPENAI_API_KEY=your-api-key
```

Cloudinary credentials can be configured using `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, and `CLOUDINARY_API_SECRET`. Never commit credentials.

```bash
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

Interactive API documentation: http://localhost:8000/docs

### Frontend

```bash
cd Frontend/plan-whisperer-65-main
npm ci
npm run dev
```

Run the backend on port 8000 for local development. The frontend development server runs on port 5173.

## Repository structure

```text
Backend/                     FastAPI services, models, migrations and tests
Frontend/plan-whisperer-65-main/  React application
```

## Security

Keep environment files and credentials out of version control. Configure a strong JWT secret and restrict access to external services before deployment.
