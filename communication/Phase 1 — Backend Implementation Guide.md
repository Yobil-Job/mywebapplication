# Phase 1 — Backend Implementation Guide: Auth & Project Core

> **When reading this file:** Follow every step in order. Each step has an objective, exact files to create, exact code to write, and a verification command. Do not skip steps. Do not modify files from previous steps unless instructed.

---

## Step 1 — Project Scaffold & Dependencies

**Objective:** Create the `backend/` directory structure and install all Python dependencies.

**What to do:**
1. Create this exact directory tree under `construction/backend/`:
```
backend/
├── app/
│   ├── __init__.py
│   ├── models/
│   │   └── __init__.py
│   ├── schemas/
│   │   └── __init__.py
│   ├── routers/
│   │   └── __init__.py
│   ├── services/
│   │   └── __init__.py
│   └── middleware/
│       └── __init__.py
├── tests/
│   └── __init__.py
├── alembic/
│   └── versions/
└── uploads/
```
2. All `__init__.py` files should be empty (just create them so Python treats directories as packages).
3. Create `uploads/` with a `.gitkeep` file inside it (empty file, just so git tracks the directory).

**File to create — `backend/requirements.txt`:**
```
fastapi==0.115.12
uvicorn[standard]==0.34.2
sqlalchemy[asyncio]==2.0.41
asyncpg==0.30.0
alembic==1.15.2
pydantic[email]==2.11.3
python-jose[cryptography]==3.4.0
passlib[bcrypt]==1.7.4
python-multipart==0.0.20
python-dotenv==1.1.0
pytest==8.4.1
httpx==0.28.1
pytest-asyncio==1.0.0
```

**File to create — `backend/.env`:**
```
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/sitesense
JWT_SECRET_KEY=a7f3b9c2d1e4f5a6b8c0d2e4f6a8b1c3d5e7f9a0b2c4d6e8f0a2b4c6d8e0f2a4
JWT_ALGORITHM=HS256
JWT_EXPIRATION_MINUTES=1440
```
> NOTE: Change `postgres:postgres` to match your local PostgreSQL credentials. The JWT_SECRET_KEY above is a sample — any random 64-char string works.

**File to create — `backend/.gitignore`:**
```
__pycache__/
*.pyc
.env
uploads/*
!uploads/.gitkeep
*.egg-info/
dist/
.venv/
```

**Verification:**
```bash
cd backend
python -m venv .venv
.venv/Scripts/activate          # Windows
pip install -r requirements.txt
python -c "import fastapi; print(fastapi.__version__)"
```
Expected: prints `0.115.12` (or similar). No import errors.

---

## Step 2 — Config & Database Engine

**Objective:** Create the settings loader and async SQLAlchemy engine/session.

**File to create — `backend/app/config.py`:**
```python
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    DATABASE_URL: str
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION_MINUTES: int = 1440

    model_config = {"env_file": ".env"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
```

**File to create — `backend/app/database.py`:**
```python
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase
from app.config import get_settings

settings = get_settings()

engine = create_async_engine(settings.DATABASE_URL, echo=False)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def get_db():
    async with async_session() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
```

**What this does:** `get_db` is a FastAPI dependency that gives each request its own DB session and auto-commits on success / rolls back on error.

**Verification:**
```bash
cd backend
python -c "from app.config import get_settings; s = get_settings(); print('DB URL:', s.DATABASE_URL[:30])"
```
Expected: prints the first 30 chars of your database URL. No errors.

---

## Step 3 — ORM Models

**Objective:** Define the three tables for Phase 1 as SQLAlchemy models.

**File to create — `backend/app/models/user.py`:**
```python
import uuid
from datetime import datetime, timezone
from sqlalchemy import String, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="owner")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
```

**File to create — `backend/app/models/project.py`:**
```python
import uuid
from datetime import datetime, timezone
from sqlalchemy import String, Integer, Numeric, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    owner_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    location: Mapped[str | None] = mapped_column(String(255), nullable=True)
    budget: Mapped[float | None] = mapped_column(Numeric(12, 2), nullable=True)
    duration_months: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="setup_pending")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
```

**File to create — `backend/app/models/project_member.py`:**
```python
import uuid
from datetime import datetime, timezone
from sqlalchemy import String, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class ProjectMember(Base):
    __tablename__ = "project_members"
    __table_args__ = (
        UniqueConstraint("project_id", "user_id", name="uq_project_user"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    project_id: Mapped[str] = mapped_column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
```

**File to update — `backend/app/models/__init__.py`:**
```python
from app.models.user import User
from app.models.project import Project
from app.models.project_member import ProjectMember

__all__ = ["User", "Project", "ProjectMember"]
```

**Verification:**
```bash
cd backend
python -c "from app.models import User, Project, ProjectMember; print('Models loaded OK')"
```
Expected: `Models loaded OK`. No import errors.

---

## Step 4 — Alembic Setup & Migration

**Objective:** Initialize Alembic and create the first migration that creates all 3 tables.

**What to do:**
1. Initialize Alembic in the `backend/` directory:
```bash
cd backend
alembic init alembic
```
This creates `alembic/` and `alembic.ini`. We already created the `alembic/` dir in Step 1, so Alembic may ask to overwrite — say yes.

2. Edit `backend/alembic.ini` — find the `sqlalchemy.url` line and replace it with:
```
sqlalchemy.url = postgresql+asyncpg://postgres:postgres@localhost:5432/sitesense
```
> Match the same credentials from your `.env` `DATABASE_URL`.

3. Edit `backend/alembic/env.py` — replace its entire contents with:
```python
import asyncio
from logging.config import fileConfig
from sqlalchemy.ext.asyncio import create_async_engine
from alembic import context
from app.database import Base
from app.models import User, Project, ProjectMember  # noqa: F401 — ensure models are imported

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(url=url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection):
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    connectable = create_async_engine(config.get_main_option("sqlalchemy.url"))
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
```

4. Create the migration file `backend/alembic/versions/001_initial.py`:
```python
"""initial tables: users, projects, project_members

Revision ID: 001
Revises:
Create Date: 2026-07-10
"""
from alembic import op
import sqlalchemy as sa

revision = "001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("email", sa.String(255), unique=True, nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("role", sa.String(20), nullable=False, server_default="owner"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "projects",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("owner_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("location", sa.String(255), nullable=True),
        sa.Column("budget", sa.Numeric(12, 2), nullable=True),
        sa.Column("duration_months", sa.Integer, nullable=True),
        sa.Column("status", sa.String(50), nullable=False, server_default="setup_pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_projects_owner_id", "projects", ["owner_id"])

    op.create_table(
        "project_members",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("project_id", sa.String(36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("role", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("project_id", "user_id", name="uq_project_user"),
    )
    op.create_index("ix_project_members_project_id", "project_members", ["project_id"])
    op.create_index("ix_project_members_user_id", "project_members", ["user_id"])


def downgrade() -> None:
    op.drop_table("project_members")
    op.drop_table("projects")
    op.drop_table("users")
```

5. Run the migration:
```bash
cd backend
alembic upgrade head
```

**Verification:**
```bash
# Using psql or any DB client, check the tables exist:
psql -U postgres -d sitesense -c "\dt"
```
Expected output should list: `users`, `projects`, `project_members`.

---

## Step 5 — Auth Service (Password Hashing + JWT)

**Objective:** Create the service layer that handles password hashing and JWT token creation/verification.

**File to create — `backend/app/services/__init__.py`:**
```python
# intentionally empty
```

**File to create — `backend/app/services/auth.py`:**
```python
from datetime import datetime, timedelta, timezone
from passlib.context import CryptContext
from jose import JWTError, jwt
from app.config import get_settings

settings = get_settings()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(user_id: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.JWT_EXPIRATION_MINUTES)
    payload = {"sub": user_id, "exp": expire}
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> str | None:
    """Returns user_id if token is valid, None otherwise."""
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        return payload.get("sub")
    except JWTError:
        return None
```

**Verification:**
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
Expected: both lines print `True`. No errors.

---

## Step 6 — Auth Middleware (get_current_user Dependency)

**Objective:** Create a FastAPI dependency that extracts and validates the JWT from the request header, and returns the current user ORM object.

**File to create — `backend/app/middleware/__init__.py`:**
```python
# intentionally empty
```

**File to create — `backend/app/middleware/auth.py`:**
```python
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models.user import User
from app.services.auth import decode_access_token

security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> User:
    token = credentials.credentials
    user_id = decode_access_token(token)
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    return user
```

**What this does:** Any route that declares `current_user: User = Depends(get_current_user)` will automatically require a valid `Authorization: Bearer <token>` header. If missing/invalid, returns 401.

**Verification:**
```bash
cd backend
python -c "from app.middleware.auth import get_current_user; print('Middleware loaded OK')"
```
Expected: `Middleware loaded OK`.

---

## Step 7 — Pydantic Schemas (Auth)

**Objective:** Define request/response schemas for auth endpoints.

**File to create — `backend/app/schemas/__init__.py`:**
```python
# intentionally empty
```

**File to create — `backend/app/schemas/auth.py`:**
```python
from pydantic import BaseModel, EmailStr, field_validator
from datetime import datetime


class UserRegister(BaseModel):
    name: str
    email: EmailStr
    password: str
    role: str = "owner"

    @field_validator("role")
    @classmethod
    def role_must_be_valid(cls, v: str) -> str:
        if v not in ("owner", "contributor"):
            raise ValueError("role must be 'owner' or 'contributor'")
        return v

    @field_validator("password")
    @classmethod
    def password_min_length(cls, v: str) -> str:
        if len(v) < 6:
            raise ValueError("password must be at least 6 characters")
        return v


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: str
    name: str
    email: str
    role: str
    created_at: datetime

    model_config = {"from_attributes": True}


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
```

**Verification:**
```bash
cd backend
python -c "from app.schemas.auth import UserRegister, UserLogin, UserResponse, LoginResponse; print('Schemas loaded OK')"
```

---

## Step 8 — Auth Router (Register + Login + Me)

**Objective:** Build the 3 auth endpoints.

**File to create — `backend/app/routers/__init__.py`:**
```python
# intentionally empty
```

**File to create — `backend/app/routers/auth.py`:**
```python
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models.user import User
from app.schemas.auth import UserRegister, UserLogin, UserResponse, LoginResponse
from app.services.auth import hash_password, verify_password, create_access_token
from app.middleware.auth import get_current_user

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(user_in: UserRegister, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == user_in.email))
    if result.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )
    user = User(
        name=user_in.name,
        email=user_in.email,
        password_hash=hash_password(user_in.password),
        role=user_in.role,
    )
    db.add(user)
    await db.flush()
    return user


@router.post("/login", response_model=LoginResponse)
async def login(credentials: UserLogin, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == credentials.email))
    user = result.scalar_one_or_none()
    if user is None or not verify_password(credentials.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    token = create_access_token(user.id)
    return LoginResponse(
        access_token=token,
        user=UserResponse.model_validate(user),
    )


@router.get("/me", response_model=UserResponse)
async def me(current_user: User = Depends(get_current_user)):
    return current_user
```

**Verification:**
```bash
cd backend
python -c "from app.routers.auth import router; print('Auth router loaded OK, routes:', [r.path for r in router.routes])"
```
Expected: `Auth router loaded OK, routes: ['/register', '/login', '/me']`.

---

## Step 9 — Pydantic Schemas (Projects + Members)

**Objective:** Define request/response schemas for project and member endpoints.

**File to create — `backend/app/schemas/project.py`:**
```python
from pydantic import BaseModel
from datetime import datetime


class ProjectCreate(BaseModel):
    name: str
    location: str | None = None
    budget: float | None = None
    duration_months: int | None = None


class ProjectResponse(BaseModel):
    id: str
    owner_id: str
    name: str
    location: str | None
    budget: float | None
    duration_months: int | None
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ProjectListItem(BaseModel):
    id: str
    name: str
    location: str | None
    budget: float | None
    duration_months: int | None
    status: str
    role: str  # the current user's role on this project
    created_at: datetime

    model_config = {"from_attributes": True}


class ProjectDetail(BaseModel):
    id: str
    owner_id: str
    name: str
    location: str | None
    budget: float | None
    duration_months: int | None
    status: str
    created_at: datetime
    current_user_role: str
    member_count: int
```

**File to create — `backend/app/schemas/member.py`:**
```python
from pydantic import BaseModel, EmailStr, field_validator
from datetime import datetime


class MemberAdd(BaseModel):
    email: EmailStr
    role: str = "contributor"

    @field_validator("role")
    @classmethod
    def role_must_be_valid(cls, v: str) -> str:
        if v not in ("owner", "contributor"):
            raise ValueError("role must be 'owner' or 'contributor'")
        return v


class MemberUser(BaseModel):
    id: str
    name: str
    email: str

    model_config = {"from_attributes": True}


class MemberResponse(BaseModel):
    id: str
    project_id: str
    user_id: str
    role: str
    user: MemberUser
    created_at: datetime

    model_config = {"from_attributes": True}


class MemberListItem(BaseModel):
    id: str
    user_id: str
    name: str
    email: str
    role: str
    joined_at: datetime
```

**Verification:**
```bash
cd backend
python -c "from app.schemas.project import ProjectCreate, ProjectResponse, ProjectListItem, ProjectDetail; from app.schemas.member import MemberAdd, MemberResponse, MemberListItem; print('All schemas loaded OK')"
```

---

## Step 10 — Project & Member Service Layer

**Objective:** Build the business logic for project CRUD and member management, separate from the router.

**File to create — `backend/app/services/project.py`:**
```python
from uuid import uuid4
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.models.project import Project
from app.models.project_member import ProjectMember
from app.models.user import User
from app.schemas.project import ProjectCreate


async def create_project(db: AsyncSession, owner: User, data: ProjectCreate) -> Project:
    project = Project(
        id=str(uuid4()),
        owner_id=owner.id,
        name=data.name,
        location=data.location,
        budget=data.budget,
        duration_months=data.duration_months,
        status="setup_pending",
        created_at=datetime.now(timezone.utc),
    )
    db.add(project)
    await db.flush()

    member = ProjectMember(
        id=str(uuid4()),
        project_id=project.id,
        user_id=owner.id,
        role="owner",
        created_at=datetime.now(timezone.utc),
    )
    db.add(member)
    await db.flush()
    return project


async def list_projects_for_user(db: AsyncSession, user_id: str) -> list[dict]:
    result = await db.execute(
        select(Project, ProjectMember.role)
        .join(ProjectMember, Project.id == ProjectMember.project_id)
        .where(ProjectMember.user_id == user_id)
        .order_by(Project.created_at.desc())
    )
    rows = result.all()
    return [
        {
            "id": project.id,
            "name": project.name,
            "location": project.location,
            "budget": float(project.budget) if project.budget else None,
            "duration_months": project.duration_months,
            "status": project.status,
            "role": role,
            "created_at": project.created_at,
        }
        for project, role in rows
    ]


async def get_project_detail(db: AsyncSession, project_id: str, user_id: str) -> dict | None:
    # Check membership
    member_result = await db.execute(
        select(ProjectMember)
        .where(ProjectMember.project_id == project_id, ProjectMember.user_id == user_id)
    )
    membership = member_result.scalar_one_or_none()
    if membership is None:
        return None  # not a member

    # Get project
    proj_result = await db.execute(select(Project).where(Project.id == project_id))
    project = proj_result.scalar_one_or_none()
    if project is None:
        return None

    # Count members
    count_result = await db.execute(
        select(func.count()).select_from(ProjectMember).where(ProjectMember.project_id == project_id)
    )
    member_count = count_result.scalar()

    return {
        "id": project.id,
        "owner_id": project.owner_id,
        "name": project.name,
        "location": project.location,
        "budget": float(project.budget) if project.budget else None,
        "duration_months": project.duration_months,
        "status": project.status,
        "created_at": project.created_at,
        "current_user_role": membership.role,
        "member_count": member_count,
    }


async def add_member_to_project(
    db: AsyncSession, project_id: str, owner_id: str, target_email: str, role: str
) -> dict | None:
    # Verify requester is owner of this project
    owner_result = await db.execute(
        select(ProjectMember)
        .where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == owner_id,
            ProjectMember.role == "owner",
        )
    )
    if owner_result.scalar_one_or_none() is None:
        return {"error": "Only project owners can add members"}

    # Find target user by email
    user_result = await db.execute(select(User).where(User.email == target_email))
    target_user = user_result.scalar_one_or_none()
    if target_user is None:
        return {"error": "User not found"}

    # Check duplicate membership
    dup_result = await db.execute(
        select(ProjectMember)
        .where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == target_user.id,
        )
    )
    if dup_result.scalar_one_or_none() is not None:
        return {"error": "User is already a member"}

    member = ProjectMember(
        id=str(uuid4()),
        project_id=project_id,
        user_id=target_user.id,
        role=role,
        created_at=datetime.now(timezone.utc),
    )
    db.add(member)
    await db.flush()

    return {
        "id": member.id,
        "project_id": member.project_id,
        "user_id": member.user_id,
        "role": member.role,
        "user": {"id": target_user.id, "name": target_user.name, "email": target_user.email},
        "created_at": member.created_at,
    }


async def list_project_members(db: AsyncSession, project_id: str, user_id: str) -> list[dict] | str:
    # Verify requester is a member
    member_result = await db.execute(
        select(ProjectMember)
        .where(ProjectMember.project_id == project_id, ProjectMember.user_id == user_id)
    )
    if member_result.scalar_one_or_none() is None:
        return "not_a_member"

    result = await db.execute(
        select(ProjectMember, User)
        .join(User, ProjectMember.user_id == User.id)
        .where(ProjectMember.project_id == project_id)
    )
    rows = result.all()
    return [
        {
            "id": member.id,
            "user_id": user.id,
            "name": user.name,
            "email": user.email,
            "role": member.role,
            "joined_at": member.created_at,
        }
        for member, user in rows
    ]
```

**Verification:**
```bash
cd backend
python -c "from app.services.project import create_project, list_projects_for_user, get_project_detail, add_member_to_project, list_project_members; print('Project service loaded OK')"
```

---

## Step 11 — Project Router (All Project + Member Endpoints)

**Objective:** Wire up the 5 project/member endpoints.

**File to create — `backend/app/routers/projects.py`:**
```python
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.user import User
from app.middleware.auth import get_current_user
from app.schemas.project import ProjectCreate, ProjectResponse, ProjectListItem, ProjectDetail
from app.schemas.member import MemberAdd, MemberResponse, MemberListItem
from app.services.project import (
    create_project,
    list_projects_for_user,
    get_project_detail,
    add_member_to_project,
    list_project_members,
)

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create(
    project_in: ProjectCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = await create_project(db, owner=current_user, data=project_in)
    return project


@router.get("", response_model=list[ProjectListItem])
async def list_projects(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await list_projects_for_user(db, user_id=current_user.id)


@router.get("/{project_id}", response_model=ProjectDetail)
async def detail(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await get_project_detail(db, project_id=project_id, user_id=current_user.id)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found or you are not a member",
        )
    return result


@router.post("/{project_id}/members", response_model=MemberResponse, status_code=status.HTTP_201_CREATED)
async def add_member(
    project_id: str,
    member_in: MemberAdd,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await add_member_to_project(
        db,
        project_id=project_id,
        owner_id=current_user.id,
        target_email=member_in.email,
        role=member_in.role,
    )
    if isinstance(result, dict) and "error" in result:
        status_code = status.HTTP_403_FORBIDDEN if "owner" in result["error"].lower() else status.HTTP_400_BAD_REQUEST
        raise HTTPException(status_code=status_code, detail=result["error"])
    return result


@router.get("/{project_id}/members", response_model=list[MemberListItem])
async def get_members(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await list_project_members(db, project_id=project_id, user_id=current_user.id)
    if result == "not_a_member":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not a member of this project",
        )
    return result
```

**Verification:**
```bash
cd backend
python -c "from app.routers.projects import router; print('Project router loaded OK, routes:', [r.path for r in router.routes])"
```
Expected: routes listed with `/`, `/{project_id}`, `/{project_id}/members`.

---

## Step 12 — FastAPI App Entry Point

**Objective:** Create the main FastAPI app, register routers, enable CORS for frontend.

**File to create — `backend/app/main.py`:**
```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import auth, projects

app = FastAPI(
    title="Sitesense API",
    description="AI-powered construction project intelligence platform",
    version="0.1.0",
)

# CORS — allow the Vite dev server (port 5173/5174) and any origin for hackathon
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(projects.router)


@app.get("/health")
async def health_check():
    return {"status": "ok"}
```

**Verification — start the server:**
```bash
cd backend
uvicorn app.main:app --reload --port 8000
```
Open `http://localhost:8000/docs` — you should see the Swagger UI with all 8 endpoints listed (3 auth + 5 project/member).

**Verification — test health:**
```bash
curl http://localhost:8000/health
```
Expected: `{"status":"ok"}`

---

## Step 13 — Seed Script

**Objective:** Create a script that populates the database with demo data for the hackathon.

**File to create — `backend/seed.py`:**
```python
"""
Run: python seed.py
Creates demo users + project for hackathon demo.
Idempotent: safe to run multiple times (skips if users already exist).
"""
import asyncio
from uuid import uuid4
from datetime import datetime, timezone
from app.database import async_session
from app.models.user import User
from app.models.project import Project
from app.models.project_member import ProjectMember
from app.services.auth import hash_password


async def seed():
    async with async_session() as db:
        # Check if already seeded
        from sqlalchemy import select
        result = await db.execute(select(User).where(User.email == "owner@demo.com"))
        if result.scalar_one_or_none() is not None:
            print("Database already seeded. Skipping.")
            return

        now = datetime.now(timezone.utc)

        # Create owner
        owner = User(
            id=str(uuid4()),
            name="John Owner",
            email="owner@demo.com",
            password_hash=hash_password("pass123"),
            role="owner",
            created_at=now,
        )
        db.add(owner)

        # Create contributor
        contributor = User(
            id=str(uuid4()),
            name="Jane Contributor",
            email="site@demo.com",
            password_hash=hash_password("pass123"),
            role="contributor",
            created_at=now,
        )
        db.add(contributor)

        # Create project
        project = Project(
            id=str(uuid4()),
            owner_id=owner.id,
            name="Skyline Tower Complex",
            location="Dubai, UAE",
            budget=25000000.00,
            duration_months=18,
            status="setup_pending",
            created_at=now,
        )
        db.add(project)

        # Add owner as member
        owner_member = ProjectMember(
            id=str(uuid4()),
            project_id=project.id,
            user_id=owner.id,
            role="owner",
            created_at=now,
        )
        db.add(owner_member)

        # Add contributor as member
        contrib_member = ProjectMember(
            id=str(uuid4()),
            project_id=project.id,
            user_id=contributor.id,
            role="contributor",
            created_at=now,
        )
        db.add(contrib_member)

        await db.commit()
        print("Seeded successfully:")
        print(f"  Owner:       owner@demo.com / pass123 (id={owner.id})")
        print(f"  Contributor: site@demo.com  / pass123 (id={contributor.id})")
        print(f"  Project:     Skyline Tower Complex (id={project.id})")


if __name__ == "__main__":
    asyncio.run(seed())
```

**Verification:**
```bash
cd backend
python seed.py
```
Expected output:
```
Seeded successfully:
  Owner:       owner@demo.com / pass123 (id=...)
  Contributor: site@demo.com  / pass123 (id=...)
  Project:     Skyline Tower Complex (id=...)
```
Run again — should print `Database already seeded. Skipping.`

---

## Step 14 — End-to-End Verification (Manual Test)

**Objective:** Confirm every endpoint works correctly against the running server.

Make sure the server is running (`uvicorn app.main:app --reload --port 8000`), then run these in order:

```bash
# 1. Register owner
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"name":"Test Owner","email":"test-owner@test.com","password":"pass123","role":"owner"}'
# → Expect 201, user object returned

# 2. Login as owner
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"test-owner@test.com","password":"pass123"}'
# → Expect 200, access_token returned. SAVE THIS TOKEN as $OWNER_TOKEN

# 3. Register contributor
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"name":"Test Contributor","email":"test-contrib@test.com","password":"pass123","role":"contributor"}'
# → Expect 201

# 4. Create project (use owner token)
curl -X POST http://localhost:8000/projects \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $OWNER_TOKEN" \
  -d '{"name":"Test Tower","location":"Abu Dhabi","budget":10000000,"duration_months":12}'
# → Expect 201, project returned. SAVE project id as $PROJECT_ID

# 5. List projects (owner sees their project)
curl http://localhost:8000/projects \
  -H "Authorization: Bearer $OWNER_TOKEN"
# → Expect 200, array with 1 project, role: "owner"

# 6. Get project detail
curl http://localhost:8000/projects/$PROJECT_ID \
  -H "Authorization: Bearer $OWNER_TOKEN"
# → Expect 200, project detail with current_user_role: "owner", member_count: 1

# 7. Add contributor to project
curl -X POST http://localhost:8000/projects/$PROJECT_ID/members \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $OWNER_TOKEN" \
  -d '{"email":"test-contrib@test.com","role":"contributor"}'
# → Expect 201, member added

# 8. Login as contributor
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"test-contrib@test.com","password":"pass123"}'
# → Expect 200, SAVE contributor token as $CONTRIB_TOKEN

# 9. Contributor lists projects (sees the project they were added to)
curl http://localhost:8000/projects \
  -H "Authorization: Bearer $CONTRIB_TOKEN"
# → Expect 200, array with 1 project, role: "contributor"

# 10. Contributor views project detail
curl http://localhost:8000/projects/$PROJECT_ID \
  -H "Authorization: Bearer $CONTRIB_TOKEN"
# → Expect 200, current_user_role: "contributor", member_count: 2

# 11. Get /me
curl http://localhost:8000/auth/me \
  -H "Authorization: Bearer $OWNER_TOKEN"
# → Expect 200, owner user info

# 12. Error cases
# No token → 401
curl http://localhost:8000/projects
# → Expect 401

# Wrong password → 401
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"test-owner@test.com","password":"wrongpass"}'
# → Expect 401

# Duplicate email → 400
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"name":"Dup","email":"test-owner@test.com","password":"pass123"}'
# → Expect 400 "Email already registered"
```

---

## Step 15 — Pytest Tests (Optional but Recommended)

**Objective:** Automated test suite for all auth and project endpoints.

**File to create — `backend/tests/conftest.py`:**
```python
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from app.main import app
from app.database import Base, get_db
from app.config import get_settings

settings = get_settings()
TEST_DB_URL = settings.DATABASE_URL.replace("sitesense", "sitesense_test")
test_engine = create_async_engine(TEST_DB_URL, echo=False)
TestSessionLocal = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)


async def override_get_db():
    async with TestSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


app.dependency_overrides[get_db] = override_get_db


@pytest_asyncio.fixture(autouse=True)
async def setup_db():
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest_asyncio.fixture
async def owner_token(client: AsyncClient) -> str:
    await client.post("/auth/register", json={
        "name": "Test Owner",
        "email": "owner@test.com",
        "password": "pass123",
        "role": "owner",
    })
    resp = await client.post("/auth/login", json={
        "email": "owner@test.com",
        "password": "pass123",
    })
    return resp.json()["access_token"]


@pytest_asyncio.fixture
async def contributor_token(client: AsyncClient) -> str:
    await client.post("/auth/register", json={
        "name": "Test Contributor",
        "email": "contrib@test.com",
        "password": "pass123",
        "role": "contributor",
    })
    resp = await client.post("/auth/login", json={
        "email": "contrib@test.com",
        "password": "pass123",
    })
    return resp.json()["access_token"]
```

> IMPORTANT: Before running tests, create the test database:
```bash
psql -U postgres -c "CREATE DATABASE sitesense_test;"
```

**File to create — `backend/tests/test_auth.py`:**
```python
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_register_success(client: AsyncClient):
    resp = await client.post("/auth/register", json={
        "name": "Alice",
        "email": "alice@test.com",
        "password": "pass123",
        "role": "owner",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["email"] == "alice@test.com"
    assert data["role"] == "owner"
    assert "password" not in data
    assert "id" in data


@pytest.mark.asyncio
async def test_register_duplicate_email(client: AsyncClient):
    await client.post("/auth/register", json={
        "name": "Alice", "email": "dup@test.com", "password": "pass123",
    })
    resp = await client.post("/auth/register", json={
        "name": "Alice2", "email": "dup@test.com", "password": "pass456",
    })
    assert resp.status_code == 400
    assert "already registered" in resp.json()["detail"]


@pytest.mark.asyncio
async def test_register_invalid_email(client: AsyncClient):
    resp = await client.post("/auth/register", json={
        "name": "Alice", "email": "not-an-email", "password": "pass123",
    })
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_register_short_password(client: AsyncClient):
    resp = await client.post("/auth/register", json={
        "name": "Alice", "email": "alice@test.com", "password": "12",
    })
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_login_success(client: AsyncClient):
    await client.post("/auth/register", json={
        "name": "Bob", "email": "bob@test.com", "password": "pass123",
    })
    resp = await client.post("/auth/login", json={
        "email": "bob@test.com", "password": "pass123",
    })
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data
    assert data["user"]["email"] == "bob@test.com"


@pytest.mark.asyncio
async def test_login_wrong_password(client: AsyncClient):
    await client.post("/auth/register", json={
        "name": "Bob", "email": "bob2@test.com", "password": "pass123",
    })
    resp = await client.post("/auth/login", json={
        "email": "bob2@test.com", "password": "wrongpass",
    })
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_login_nonexistent_email(client: AsyncClient):
    resp = await client.post("/auth/login", json={
        "email": "nobody@test.com", "password": "pass123",
    })
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_me_with_valid_token(client: AsyncClient, owner_token: str):
    resp = await client.get("/auth/me", headers={"Authorization": f"Bearer {owner_token}"})
    assert resp.status_code == 200
    assert resp.json()["email"] == "owner@test.com"


@pytest.mark.asyncio
async def test_me_without_token(client: AsyncClient):
    resp = await client.get("/auth/me")
    assert resp.status_code in (401, 403)


@pytest.mark.asyncio
async def test_me_with_invalid_token(client: AsyncClient):
    resp = await client.get("/auth/me", headers={"Authorization": "Bearer garbage"})
    assert resp.status_code == 401
```

**File to create — `backend/tests/test_projects.py`:**
```python
import pytest
from httpx import AsyncClient


async def _create_project(client: AsyncClient, token: str) -> str:
    resp = await client.post("/projects", json={
        "name": "Test Tower",
        "location": "Dubai",
        "budget": 10000000,
        "duration_months": 12,
    }, headers={"Authorization": f"Bearer {token}"})
    return resp.json()["id"]


@pytest.mark.asyncio
async def test_create_project_success(client: AsyncClient, owner_token: str):
    resp = await client.post("/projects", json={
        "name": "New Tower", "location": "Abu Dhabi", "budget": 5000000, "duration_months": 6,
    }, headers={"Authorization": f"Bearer {owner_token}"})
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "New Tower"
    assert data["status"] == "setup_pending"


@pytest.mark.asyncio
async def test_create_project_unauthenticated(client: AsyncClient):
    resp = await client.post("/projects", json={"name": "X"})
    assert resp.status_code in (401, 403)


@pytest.mark.asyncio
async def test_list_projects_owner(client: AsyncClient, owner_token: str):
    await _create_project(client, owner_token)
    resp = await client.get("/projects", headers={"Authorization": f"Bearer {owner_token}"})
    assert resp.status_code == 200
    projects = resp.json()
    assert len(projects) >= 1
    assert projects[0]["role"] == "owner"


@pytest.mark.asyncio
async def test_list_projects_contributor(client: AsyncClient, owner_token: str, contributor_token: str):
    project_id = await _create_project(client, owner_token)
    await client.post(f"/projects/{project_id}/members", json={
        "email": "contrib@test.com", "role": "contributor",
    }, headers={"Authorization": f"Bearer {owner_token}"})
    resp = await client.get("/projects", headers={"Authorization": f"Bearer {contributor_token}"})
    assert resp.status_code == 200
    assert any(p["id"] == project_id for p in resp.json())


@pytest.mark.asyncio
async def test_get_project_detail_owner(client: AsyncClient, owner_token: str):
    project_id = await _create_project(client, owner_token)
    resp = await client.get(f"/projects/{project_id}", headers={"Authorization": f"Bearer {owner_token}"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["current_user_role"] == "owner"
    assert data["member_count"] == 1


@pytest.mark.asyncio
async def test_get_project_detail_non_member(client: AsyncClient, owner_token: str, contributor_token: str):
    project_id = await _create_project(client, owner_token)
    resp = await client.get(f"/projects/{project_id}", headers={"Authorization": f"Bearer {contributor_token}"})
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_add_member_owner(client: AsyncClient, owner_token: str):
    project_id = await _create_project(client, owner_token)
    resp = await client.post(f"/projects/{project_id}/members", json={
        "email": "contrib@test.com", "role": "contributor",
    }, headers={"Authorization": f"Bearer {owner_token}"})
    assert resp.status_code == 201
    assert resp.json()["role"] == "contributor"


@pytest.mark.asyncio
async def test_add_member_contributor_forbidden(client: AsyncClient, owner_token: str, contributor_token: str):
    project_id = await _create_project(client, owner_token)
    resp = await client.post(f"/projects/{project_id}/members", json={
        "email": "contrib@test.com", "role": "contributor",
    }, headers={"Authorization": f"Bearer {contributor_token}"})
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_add_member_nonexistent_email(client: AsyncClient, owner_token: str):
    project_id = await _create_project(client, owner_token)
    resp = await client.post(f"/projects/{project_id}/members", json={
        "email": "ghost@test.com", "role": "contributor",
    }, headers={"Authorization": f"Bearer {owner_token}"})
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_list_members(client: AsyncClient, owner_token: str):
    project_id = await _create_project(client, owner_token)
    await client.post(f"/projects/{project_id}/members", json={
        "email": "contrib@test.com", "role": "contributor",
    }, headers={"Authorization": f"Bearer {owner_token}"})
    resp = await client.get(f"/projects/{project_id}/members", headers={"Authorization": f"Bearer {owner_token}"})
    assert resp.status_code == 200
    members = resp.json()
    assert len(members) == 2
```

**Run tests:**
```bash
cd backend
pytest tests/ -v
```
Expected: All tests pass. No failures.

---

## Checklist Before Moving to Phase 2

- [ ] Server starts without errors: `uvicorn app.main:app --reload --port 8000`
- [ ] Swagger docs load at `http://localhost:8000/docs`
- [ ] Register works (returns 201 with user, no password_hash)
- [ ] Login works (returns JWT + user)
- [ ] /me works with valid token, returns 401 without
- [ ] Create project works, owner auto-added as member
- [ ] List projects shows correct projects per user role
- [ ] Get project detail shows `current_user_role` and `member_count`
- [ ] Add member by email works (owner only)
- [ ] List members returns all members with names
- [ ] Seed script works idempotently
- [ ] All pytest tests pass
- [ ] Frontend can reach all backend endpoints (CORS enabled)
