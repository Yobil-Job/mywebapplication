# Phase 1 -- Steps 1-14: Verification & Testing

## What Was Implemented

### Step 1 — Project Scaffold & Dependencies
- `backend/` directory with all required subdirectories
- All `__init__.py` files for Python package recognition
- `backend/uploads/.gitkeep` for file upload directory
- `backend/requirements.txt` with all dependencies
- `backend/.env` with database and JWT config
- `backend/.gitignore`

### Step 2 — Config & Database Engine
- `backend/app/config.py` — loads settings from `.env` via pydantic-settings
- `backend/app/database.py` — async SQLAlchemy engine, session factory, `get_db` dependency

### Step 3 — ORM Models
- `backend/app/models/user.py` — `User` table (id, name, email, password_hash, role, created_at)
- `backend/app/models/project.py` — `Project` table (id, owner_id, name, location, budget, duration_months, status, created_at)
- `backend/app/models/project_member.py` — `ProjectMember` table (id, project_id, user_id, role, created_at + unique constraint)
- `backend/app/models/__init__.py` — exports all 3 models

### Step 4 — Alembic Setup & Migration
- `backend/alembic.ini` — Alembic config pointing to SQLite
- `backend/alembic/env.py` — async migration runner
- `backend/alembic/script.py.mako` — migration template
- `backend/alembic/versions/001_initial.py` — creates users, projects, project_members tables

### Step 5 — Auth Service (Password Hashing + JWT)
- `backend/app/services/auth.py` — `hash_password`, `verify_password`, `create_access_token`, `decode_access_token`

### Step 6 — Auth Middleware
- `backend/app/middleware/auth.py` — `get_current_user` FastAPI dependency (validates JWT, returns User ORM object)

### Step 7 — Pydantic Schemas (Auth)
- `backend/app/schemas/auth.py` — `UserRegister`, `UserLogin`, `UserResponse`, `LoginResponse`

### Step 8 — Auth Router
- `backend/app/routers/auth.py` — 3 endpoints: `POST /auth/register`, `POST /auth/login`, `GET /auth/me`

### Step 9 — Pydantic Schemas (Projects + Members)
- `backend/app/schemas/project.py` — `ProjectCreate`, `ProjectResponse`, `ProjectListItem`, `ProjectDetail`
- `backend/app/schemas/member.py` — `MemberAdd`, `MemberUser`, `MemberResponse`, `MemberListItem`

### Step 10 — Project & Member Service Layer
- `backend/app/services/project.py` — `create_project`, `list_projects_for_user`, `get_project_detail`, `add_member_to_project`, `list_project_members`

### Step 11 — Project Router
- `backend/app/routers/projects.py` — 5 endpoints: `POST /projects`, `GET /projects`, `GET /projects/{id}`, `POST /projects/{id}/members`, `GET /projects/{id}/members`

### Step 12 — FastAPI App Entry Point
- `backend/app/main.py` — FastAPI app with CORS, auth + projects routers, `/health` endpoint

### Step 13 — Seed Script
- `backend/seed.py` — creates demo users (`owner@demo.com`, `site@demo.com`) and project (`Skyline Tower Complex`)

### Step 14 — End-to-End Verification
- All 8 endpoints tested against running server
- 29 test assertions, all passing

**Database:** Using SQLite for development (file: `sitesense.db`). To switch to PostgreSQL later, change `DATABASE_URL` in `.env`.

---

## How to Verify Each Step

### Step 1 Verification

**1. Check directory structure exists:**
```bash
cd backend
dir /s /b
```
Expected output should include all directories and files listed above.

**2. Check fastapi imports correctly:**
```bash
cd backend
python -c "import fastapi; print(fastapi.__version__)"
```
Expected: prints `0.115.6` (or similar version). No errors.

**3. Check all packages are installed:**
```bash
cd backend
python -c "import fastapi, sqlalchemy, aiosqlite, jose, passlib, pydantic_settings; print('All packages OK')"
```
Expected: `All packages OK`

**4. Check `.env` is readable:**
```bash
cd backend
type .env
```
Expected: shows `DATABASE_URL=sqlite+aiosqlite:///./sitesense.db`, `JWT_SECRET_KEY`, `JWT_ALGORITHM`, `JWT_EXPIRATION_MINUTES`

### Step 2 Verification

**1. Config loads from `.env`:**
```bash
cd backend
python -c "from app.config import get_settings; s = get_settings(); print('DB URL:', s.DATABASE_URL)"
```
Expected: prints `sqlite+aiosqlite:///./sitesense.db`. No errors.

**2. Database module imports correctly:**
```bash
cd backend
python -c "from app.database import Base, get_db, engine; print('Base:', Base); print('Engine:', engine.url)"
```
Expected: prints the Base class and the SQLite engine URL. No errors.

**3. Settings fields are accessible:**
```bash
cd backend
python -c "from app.config import get_settings; s = get_settings(); print('Algorithm:', s.JWT_ALGORITHM); print('Expiry:', s.JWT_EXPIRATION_MINUTES, 'minutes')"
```
Expected: prints `HS256` and `1440`.

**4. SQLite file is created on first connection:**
```bash
cd backend
python -c "
import asyncio
from app.database import engine, Base
async def test():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print('SQLite DB created OK')
asyncio.run(test())
"
dir sitesense.db
```
Expected: `sitesense.db` file exists in `backend/`.

### Step 3 Verification

**1. Models import correctly:**
```bash
cd backend
python -c "from app.models import User, Project, ProjectMember; print('Models loaded OK')"
```
Expected: `Models loaded OK`

**2. Check model columns:**
```bash
cd backend
python -c "
from app.models import User, Project, ProjectMember
print('User columns:', [c.name for c in User.__table__.columns])
print('Project columns:', [c.name for c in Project.__table__.columns])
print('Member columns:', [c.name for c in ProjectMember.__table__.columns])
"
```
Expected:
```
User columns: ['id', 'name', 'email', 'password_hash', 'role', 'created_at']
Project columns: ['id', 'owner_id', 'name', 'location', 'budget', 'duration_months', 'status', 'created_at']
Member columns: ['id', 'project_id', 'user_id', 'role', 'created_at']
```

**3. Check foreign keys:**
```bash
cd backend
python -c "
from app.models import Project, ProjectMember
print('Project FKs:', [fk.column.name for fk in Project.__table__.foreign_keys])
print('Member FKs:', [fk.column.name for fk in ProjectMember.__table__.foreign_keys])
"
```

### Step 4 Verification

**1. Tables exist in SQLite:**
```bash
cd backend
python -c "
import sqlite3
conn = sqlite3.connect('sitesense.db')
cursor = conn.execute(\"SELECT name FROM sqlite_master WHERE type='table' ORDER BY name\")
tables = [row[0] for row in cursor.fetchall()]
print('Tables:', tables)
conn.close()
"
```
Expected: `Tables: ['alembic_version', 'project_members', 'projects', 'users']`

**2. Migration version:**
```bash
cd backend
python -c "
import sqlite3
conn = sqlite3.connect('sitesense.db')
cursor = conn.execute('SELECT version_num FROM alembic_version')
version = cursor.fetchone()[0]
print('Migration version:', version)
conn.close()
"
```
Expected: `Migration version: 001`

### Step 5 Verification

**1. Password hashing and verification:**
```bash
cd backend
python -c "
from app.services.auth import hash_password, verify_password
h = hash_password('test123')
print('Hash OK:', verify_password('test123', h))
print('Wrong password:', verify_password('wrongpass', h))
"
```
Expected: `Hash OK: True`, `Wrong password: False`

**2. JWT token create and decode:**
```bash
cd backend
python -c "
from app.services.auth import create_access_token, decode_access_token
token = create_access_token('user-123')
print('Token created:', len(token) > 20)
print('Decoded correctly:', decode_access_token(token) == 'user-123')
print('Bad token returns None:', decode_access_token('garbage') is None)
"
```
Expected: all three lines print `True`

**3. Full auth service test:**
```bash
cd backend
python -c "
from app.services.auth import hash_password, verify_password, create_access_token, decode_access_token
h = hash_password('test123')
print('Hash OK:', verify_password('test123', h))
token = create_access_token('user-123')
print('Token OK:', decode_access_token(token) == 'user-123')
"
```
Expected: both lines print `True`

### Step 6 Verification

**1. Middleware imports correctly:**
```bash
cd backend
python -c "from app.middleware.auth import get_current_user; print('Middleware loaded OK')"
```
Expected: `Middleware loaded OK`

**2. Check it's an async function (FastAPI dependency):**
```bash
cd backend
python -c "
import inspect
from app.middleware.auth import get_current_user
print('Is async:', inspect.iscoroutinefunction(get_current_user))
"
```
Expected: `Is async: True`

### Step 7 Verification

**1. Schemas import correctly:**
```bash
cd backend
python -c "from app.schemas.auth import UserRegister, UserLogin, UserResponse, LoginResponse; print('Schemas loaded OK')"
```
Expected: `Schemas loaded OK`

**2. Validate schema fields:**
```bash
cd backend
python -c "
from app.schemas.auth import UserRegister, UserLogin, UserResponse, LoginResponse
print('UserRegister fields:', list(UserRegister.model_fields.keys()))
print('UserLogin fields:', list(UserLogin.model_fields.keys()))
print('UserResponse fields:', list(UserResponse.model_fields.keys()))
print('LoginResponse fields:', list(LoginResponse.model_fields.keys()))
"
```
Expected:
```
UserRegister fields: ['name', 'email', 'password', 'role']
UserLogin fields: ['email', 'password']
UserResponse fields: ['id', 'name', 'email', 'role', 'created_at']
LoginResponse fields: ['access_token', 'token_type', 'user']
```

**3. Test validation rules:**
```bash
cd backend
python -c "
from app.schemas.auth import UserRegister
from pydantic import ValidationError

# Valid registration
u = UserRegister(name='Test', email='test@test.com', password='pass123')
print('Valid register OK:', u.role == 'owner')

# Short password should fail
try:
    UserRegister(name='Test', email='test@test.com', password='12')
    print('Short password: SHOULD HAVE FAILED')
except ValidationError:
    print('Short password: correctly rejected')

# Invalid role should fail
try:
    UserRegister(name='Test', email='test@test.com', password='pass123', role='admin')
    print('Invalid role: SHOULD HAVE FAILED')
except ValidationError:
    print('Invalid role: correctly rejected')
"
```
Expected: all three print OK/rejected correctly

### Step 8 Verification

**1. Auth router imports correctly:**
```bash
cd backend
python -c "from app.routers.auth import router; print('Auth router loaded OK, routes:', [r.path for r in router.routes])"
```
Expected: `Auth router loaded OK, routes: ['/auth/register', '/auth/login', '/auth/me']`

**2. Check route methods:**
```bash
cd backend
python -c "
from app.routers.auth import router
for route in router.routes:
    methods = list(route.methods) if hasattr(route, 'methods') else ['N/A']
    print(f'{route.path}: {methods}')
"
```
Expected:
```
/auth/register: ['POST']
/auth/login: ['POST']
/auth/me: ['GET']
```

### Step 9 Verification

**1. All project/member schemas import:**
```bash
cd backend
python -c "from app.schemas.project import ProjectCreate, ProjectResponse, ProjectListItem, ProjectDetail; from app.schemas.member import MemberAdd, MemberResponse, MemberListItem; print('All schemas loaded OK')"
```
Expected: `All schemas loaded OK`

**2. Check schema fields:**
```bash
cd backend
python -c "
from app.schemas.project import ProjectCreate, ProjectDetail
from app.schemas.member import MemberAdd, MemberListItem
print('ProjectCreate fields:', list(ProjectCreate.model_fields.keys()))
print('ProjectDetail fields:', list(ProjectDetail.model_fields.keys()))
print('MemberAdd fields:', list(MemberAdd.model_fields.keys()))
print('MemberListItem fields:', list(MemberListItem.model_fields.keys()))
"
```
Expected:
```
ProjectCreate fields: ['name', 'location', 'budget', 'duration_months']
ProjectDetail fields: ['id', 'owner_id', 'name', 'location', 'budget', 'duration_months', 'status', 'created_at', 'current_user_role', 'member_count']
MemberAdd fields: ['email', 'role']
MemberListItem fields: ['id', 'user_id', 'name', 'email', 'role', 'joined_at']
```

### Step 10 Verification

**1. Project service imports:**
```bash
cd backend
python -c "from app.services.project import create_project, list_projects_for_user, get_project_detail, add_member_to_project, list_project_members; print('Project service loaded OK')"
```
Expected: `Project service loaded OK`

**2. Check all functions exist and are async:**
```bash
cd backend
python -c "
import inspect
from app.services.project import create_project, list_projects_for_user, get_project_detail, add_member_to_project, list_project_members
for name, fn in [('create_project', create_project), ('list_projects_for_user', list_projects_for_user), ('get_project_detail', get_project_detail), ('add_member_to_project', add_member_to_project), ('list_project_members', list_project_members)]:
    print(f'{name}: async={inspect.iscoroutinefunction(fn)}')
"
```
Expected: all 5 print `async=True`

### Step 11 Verification

**1. Project router imports:**
```bash
cd backend
python -c "from app.routers.projects import router; print('Project router loaded OK, routes:', [r.path for r in router.routes])"
```
Expected: routes with `/projects`, `/projects/{project_id}`, `/projects/{project_id}/members`

**2. Check route methods:**
```bash
cd backend
python -c "
from app.routers.projects import router
for route in router.routes:
    methods = list(route.methods) if hasattr(route, 'methods') else ['N/A']
    print(f'{route.path}: {methods}')
"
```
Expected:
```
/projects: ['POST']
/projects: ['GET']
/projects/{project_id}: ['GET']
/projects/{project_id}/members: ['POST']
/projects/{project_id}/members: ['GET']
```

### Step 12 Verification

**1. Start the server:**
```bash
cd backend
python -m uvicorn app.main:app --port 8000
```

**2. Test health endpoint (in another terminal):**
```bash
curl http://localhost:8000/health
```
Expected: `{"status":"ok"}`

**3. Open Swagger docs:**
Visit `http://localhost:8000/docs` — should show 8 endpoints (3 auth + 5 project/member).

**4. Stop the server:** Press `Ctrl+C` in the server terminal.

### Step 13 Verification

**1. Run seed script:**
```bash
cd backend
python seed.py
```
Expected:
```
Seeded successfully:
  Owner:       owner@demo.com / pass123 (id=...)
  Contributor: site@demo.com  / pass123 (id=...)
  Project:     Skyline Tower Complex (id=...)
```

**2. Run again — should skip:**
```bash
python seed.py
```
Expected: `Database already seeded. Skipping.`

**3. Verify seeded data in SQLite:**
```bash
cd backend
python -c "
import sqlite3
conn = sqlite3.connect('sitesense.db')
print('Users:')
for row in conn.execute('SELECT name, email, role FROM users'):
    print(f'  {row[0]} ({row[1]}) - {row[2]}')
print('Projects:')
for row in conn.execute('SELECT name, location, budget FROM projects'):
    print(f'  {row[0]} - {row[1]}')
print('Members:')
for row in conn.execute('SELECT u.name, p.name, pm.role FROM project_members pm JOIN users u ON pm.user_id = u.id JOIN projects p ON pm.project_id = p.id'):
    print(f'  {row[0]} on {row[1]} - {row[2]}')
conn.close()
"
```

### Step 14 Verification

**Run full end-to-end test against running server:**

1. Start server: `python -m uvicorn app.main:app --port 8000`
2. Run all 12 test scenarios (29 assertions) covering:
   - Register owner (201)
   - Login owner (200 + token)
   - Register contributor (201)
   - Create project (201)
   - List projects as owner (200, 1 project, role: owner)
   - Get project detail (owner_role, member_count: 1)
   - Add contributor to project (201)
   - Login contributor (200 + token)
   - Contributor lists projects (200, 1 project, role: contributor)
   - Contributor views detail (contributor_role, member_count: 2)
   - Get /me (200, correct email)
   - Error cases: no token (401/403), wrong password (401), duplicate email (400)
3. Expected: **29 passed, 0 failed**

---

## Full Test Sequence

Run these commands in order from the `backend/` directory:

```bash
cd backend

# 1. Verify all key packages
python -c "import fastapi, sqlalchemy, aiosqlite, jose, passlib, pydantic_settings; print('All packages OK')"

# 2. Verify config loads
python -c "from app.config import get_settings; s = get_settings(); print('DB URL:', s.DATABASE_URL)"

# 3. Verify models import
python -c "from app.models import User, Project, ProjectMember; print('Models loaded OK')"

# 4. Verify model columns
python -c "
from app.models import User, Project, ProjectMember
print('User columns:', [c.name for c in User.__table__.columns])
print('Project columns:', [c.name for c in Project.__table__.columns])
print('Member columns:', [c.name for c in ProjectMember.__table__.columns])
"

# 5. Verify tables in SQLite
python -c "
import sqlite3
conn = sqlite3.connect('sitesense.db')
cursor = conn.execute(\"SELECT name FROM sqlite_master WHERE type='table' ORDER BY name\")
tables = [row[0] for row in cursor.fetchall()]
print('Tables:', tables)
conn.close()
"

# 6. Verify migration version
python -c "
import sqlite3
conn = sqlite3.connect('sitesense.db')
cursor = conn.execute('SELECT version_num FROM alembic_version')
version = cursor.fetchone()[0]
print('Migration version:', version)
conn.close()
"

# 7. Verify auth service
python -c "
from app.services.auth import hash_password, verify_password, create_access_token, decode_access_token
h = hash_password('test123')
print('Hash OK:', verify_password('test123', h))
token = create_access_token('user-123')
print('Token OK:', decode_access_token(token) == 'user-123')
"

# 8. Verify middleware
python -c "from app.middleware.auth import get_current_user; print('Middleware loaded OK')"

# 9. Verify schemas
python -c "from app.schemas.auth import UserRegister, UserLogin, UserResponse, LoginResponse; print('Schemas loaded OK')"

# 10. Verify auth router
python -c "from app.routers.auth import router; print('Auth router loaded OK, routes:', [r.path for r in router.routes])"

# 11. Verify project/member schemas
python -c "from app.schemas.project import ProjectCreate, ProjectResponse, ProjectListItem, ProjectDetail; from app.schemas.member import MemberAdd, MemberResponse, MemberListItem; print('All schemas loaded OK')"

# 12. Verify project service
python -c "from app.services.project import create_project, list_projects_for_user, get_project_detail, add_member_to_project, list_project_members; print('Project service loaded OK')"

# 13. Verify project router
python -c "from app.routers.projects import router; print('Project router loaded OK, routes:', [r.path for r in router.routes])"

# 14. Verify FastAPI app imports
python -c "from app.main import app; print('FastAPI app loaded OK, title:', app.title)"

# 15. Verify seed script
python seed.py
```

## Expected Results

| Command | Expected Output |
|---------|----------------|
| `All packages OK` | No import errors |
| `get_settings()` | `DB URL: sqlite+aiosqlite:///./sitesense.db` |
| `Models loaded OK` | No import errors |
| User columns | `['id', 'name', 'email', 'password_hash', 'role', 'created_at']` |
| Project columns | `['id', 'owner_id', 'name', 'location', 'budget', 'duration_months', 'status', 'created_at']` |
| Member columns | `['id', 'project_id', 'user_id', 'role', 'created_at']` |
| Tables | `['alembic_version', 'project_members', 'projects', 'users']` |
| Migration version | `001` |
| `Hash OK:` | `True` |
| `Token OK:` | `True` |
| `Middleware loaded OK` | No import errors |
| `Schemas loaded OK` | No import errors |
| `Auth router loaded OK` | `['/auth/register', '/auth/login', '/auth/me']` |
| `All schemas loaded OK` | No import errors |
| `Project service loaded OK` | No import errors |
| `Project router loaded OK` | `['/projects', '/projects/{project_id}', '/projects/{project_id}/members']` |
| `FastAPI app loaded OK` | `title: Sitesense API` |
| `python seed.py` | `Seeded successfully:` or `Database already seeded. Skipping.` |

## Switching to PostgreSQL

When ready for production, change `backend/.env`:
```
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/sitesense
```
No code changes needed — SQLAlchemy abstracts the database driver.

## Notes

- Python packages are installed globally (no venv needed since no internet access)
- SQLite file (`sitesense.db`) is created automatically in `backend/` on first connection
- The `get_db` dependency will auto-commit on success and rollback on error when used in FastAPI routes
