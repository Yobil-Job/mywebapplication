# Phase 2 — Backend Implementation Guide: Document Upload + AI Extraction

> **When reading this file:** Follow every step in order. Each step has an objective, exact files to create, exact code to write, and a verification command. Do not skip steps. This builds on top of Phase 1 — the `backend/` directory, database, auth, and project endpoints already exist.

---

## Step 1 — New Dependencies

**Objective:** Install the Python libraries needed for file parsing and AI integration.

**What to do:**
1. Add these lines to the bottom of `backend/requirements.txt`:
```
pdfplumber==0.11.6
openpyxl==3.1.5
python-docx==1.1.2
openai==1.82.0
```

2. Install them:
```bash
cd backend
pip install -r requirements.txt
```

**Verification:**
```bash
python -c "import pdfplumber; import openpyxl; import docx; import openai; print('All imports OK')"
```
Expected: `All imports OK`. No errors.

---

## Step 2 — Update Config

**Objective:** Add the OpenAI API key and upload settings to the config.

**File to edit — `backend/.env`:** Add two new lines at the bottom:
```
OPENAI_API_KEY=sk-proj-your-key-here
UPLOAD_DIR=uploads
MAX_FILE_SIZE_MB=20
```
> Replace `sk-proj-your-key-here` with your real OpenAI API key. If you don't have one yet, put a placeholder — extraction won't work but everything else will.

**File to edit — `backend/app/config.py`:** Replace its entire contents with:
```python
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    DATABASE_URL: str
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION_MINUTES: int = 1440
    OPENAI_API_KEY: str = ""
    UPLOAD_DIR: str = "uploads"
    MAX_FILE_SIZE_MB: int = 20

    model_config = {"env_file": ".env"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
```

**Verification:**
```bash
python -c "from app.config import get_settings; s = get_settings(); print('Upload dir:', s.UPLOAD_DIR, '| Max size:', s.MAX_FILE_SIZE_MB)"
```
Expected: `Upload dir: uploads | Max size: 20`

---

## Step 3 — New ORM Models (5 tables)

**Objective:** Define the 5 new database tables for documents, extraction, WBS, milestones, and baselines.

**File to create — `backend/app/models/document.py`:**
```python
import uuid
from datetime import datetime, timezone
from sqlalchemy import String, Integer, Text, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    project_id: Mapped[str] = mapped_column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    type: Mapped[str] = mapped_column(String(20), nullable=False)  # contract/schedule/boq/budget
    file_url: Mapped[str] = mapped_column(String(1024), nullable=False)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    uploaded_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    extraction_status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    extraction_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
```

**File to create — `backend/app/models/project_extraction.py`:**
```python
import uuid
from datetime import datetime, timezone
from sqlalchemy import String, JSON, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class ProjectExtraction(Base):
    __tablename__ = "project_extractions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    project_id: Mapped[str] = mapped_column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), unique=True, nullable=False)
    raw_ai_output: Mapped[dict] = mapped_column(JSON, nullable=False)
    extracted_project_info: Mapped[dict] = mapped_column(JSON, nullable=False)
    extraction_model: Mapped[str] = mapped_column(String(100), nullable=False, default="gpt-4o")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="draft")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
```

**File to create — `backend/app/models/wbs_phase.py`:**
```python
import uuid
from datetime import datetime, timezone
from sqlalchemy import String, Integer, Numeric, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class WbsPhase(Base):
    __tablename__ = "wbs_phases"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    project_id: Mapped[str] = mapped_column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    extraction_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("project_extractions.id", ondelete="SET NULL"), nullable=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False)
    planned_duration_weeks: Mapped[int] = mapped_column(Integer, nullable=False)
    planned_budget: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    planned_start_offset_weeks: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="draft")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
```

**File to create — `backend/app/models/schedule_milestone.py`:**
```python
import uuid
from datetime import datetime, timezone
from sqlalchemy import String, Numeric, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class ScheduleMilestone(Base):
    __tablename__ = "schedule_milestones"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    project_id: Mapped[str] = mapped_column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    wbs_phase_id: Mapped[str] = mapped_column(String(36), ForeignKey("wbs_phases.id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    period_type: Mapped[str] = mapped_column(String(10), nullable=False)  # month/week
    period_label: Mapped[str] = mapped_column(String(50), nullable=False)
    expected_percent_complete: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="draft")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
```

**File to create — `backend/app/models/baseline.py`:**
```python
import uuid
from datetime import datetime, timezone
from sqlalchemy import String, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class Baseline(Base):
    __tablename__ = "baselines"
    __table_args__ = (
        UniqueConstraint("project_id", name="uq_baseline_project"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    project_id: Mapped[str] = mapped_column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    locked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    locked_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
```

**File to edit — `backend/app/models/__init__.py`:** Replace its entire contents with:
```python
from app.models.user import User
from app.models.project import Project
from app.models.project_member import ProjectMember
from app.models.document import Document
from app.models.project_extraction import ProjectExtraction
from app.models.wbs_phase import WbsPhase
from app.models.schedule_milestone import ScheduleMilestone
from app.models.baseline import Baseline

__all__ = [
    "User", "Project", "ProjectMember",
    "Document", "ProjectExtraction", "WbsPhase", "ScheduleMilestone", "Baseline",
]
```

**Verification:**
```bash
python -c "from app.models import Document, ProjectExtraction, WbsPhase, ScheduleMilestone, Baseline; print('New models loaded OK')"
```

---

## Step 4 — Alembic Migration for New Tables

**Objective:** Create and run a migration that adds all 5 new tables.

**File to create — `backend/alembic/versions/002_documents_extraction_baseline.py`:**
```python
"""add documents, project_extractions, wbs_phases, schedule_milestones, baselines

Revision ID: 002
Revises: 001
Create Date: 2026-07-10
"""
from alembic import op
import sqlalchemy as sa

revision = "002"
down_revision = "001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "documents",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("project_id", sa.String(36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("type", sa.String(20), nullable=False),
        sa.Column("file_url", sa.String(1024), nullable=False),
        sa.Column("file_name", sa.String(255), nullable=False),
        sa.Column("file_size", sa.Integer, nullable=False),
        sa.Column("uploaded_by", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("extraction_status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("extraction_error", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_documents_project_id", "documents", ["project_id"])

    op.create_table(
        "project_extractions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("project_id", sa.String(36), sa.ForeignKey("projects.id", ondelete="CASCADE"), unique=True, nullable=False),
        sa.Column("raw_ai_output", sa.JSON, nullable=False),
        sa.Column("extracted_project_info", sa.JSON, nullable=False),
        sa.Column("extraction_model", sa.String(100), nullable=False, server_default="gpt-4o"),
        sa.Column("status", sa.String(20), nullable=False, server_default="draft"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "wbs_phases",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("project_id", sa.String(36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("extraction_id", sa.String(36), sa.ForeignKey("project_extractions.id", ondelete="SET NULL"), nullable=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("order_index", sa.Integer, nullable=False),
        sa.Column("planned_duration_weeks", sa.Integer, nullable=False),
        sa.Column("planned_budget", sa.Numeric(12, 2), nullable=False),
        sa.Column("planned_start_offset_weeks", sa.Integer, nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="draft"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_wbs_phases_project_id", "wbs_phases", ["project_id"])

    op.create_table(
        "schedule_milestones",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("project_id", sa.String(36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("wbs_phase_id", sa.String(36), sa.ForeignKey("wbs_phases.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("period_type", sa.String(10), nullable=False),
        sa.Column("period_label", sa.String(50), nullable=False),
        sa.Column("expected_percent_complete", sa.Numeric(5, 2), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="draft"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_schedule_milestones_project_id", "schedule_milestones", ["project_id"])
    op.create_index("ix_schedule_milestones_wbs_phase_id", "schedule_milestones", ["wbs_phase_id"])

    op.create_table(
        "baselines",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("project_id", sa.String(36), sa.ForeignKey("projects.id", ondelete="CASCADE"), unique=True, nullable=False),
        sa.Column("locked_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("locked_by", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table("baselines")
    op.drop_table("schedule_milestones")
    op.drop_table("wbs_phases")
    op.drop_table("project_extractions")
    op.drop_table("documents")
```

**What to do:**
```bash
cd backend
alembic upgrade head
```

**Verification:**
```bash
psql -U postgres -d sitesense -c "\dt" | grep -E "documents|extraction|wbs|schedule_milestone|baseline"
```
Expected: all 5 new tables listed.

---

## Step 5 — File Storage Utility

**Objective:** Create a utility that saves uploaded files to disk and deletes them.

**File to create — `backend/app/lib/__init__.py`:**
```python
# intentionally empty
```

**File to create — `backend/app/lib/storage.py`:**
```python
import os
import shutil
from fastapi import UploadFile
from app.config import get_settings

settings = get_settings()


async def save_upload(project_id: str, doc_type: str, file: UploadFile) -> tuple[str, int]:
    """
    Save an uploaded file to uploads/{project_id}/{doc_type}.{ext}
    Returns (file_url, file_size).
    """
    # Get file extension from original filename
    original_name = file.filename or "file"
    ext = original_name.rsplit(".", 1)[-1].lower() if "." in original_name else "bin"

    # Build directory and filename
    project_dir = os.path.join(settings.UPLOAD_DIR, project_id)
    os.makedirs(project_dir, exist_ok=True)

    filename = f"{doc_type}.{ext}"
    file_path = os.path.join(project_dir, filename)

    # Write file
    content = await file.read()
    file_size = len(content)

    with open(file_path, "wb") as f:
        f.write(content)

    file_url = f"{settings.UPLOAD_DIR}/{project_id}/{filename}"
    return file_url, file_size


def delete_file(file_url: str) -> None:
    """Delete a file from disk. Safe to call even if file doesn't exist."""
    if os.path.exists(file_url):
        os.remove(file_url)
```

**Verification:**
```bash
python -c "from app.lib.storage import save_upload, delete_file; print('Storage utility loaded OK')"
```

---

## Step 6 — File Parser Utility

**Objective:** Create utilities that extract plain text from PDF, Excel, and Word documents.

**File to create — `backend/app/lib/file_parser.py`:**
```python
import os
from app.config import get_settings

settings = get_settings()

MAX_CHARS = 30000


def parse_file(file_url: str) -> str:
    """
    Parse a file to plain text based on extension.
    Returns extracted text (truncated to MAX_CHARS).
    Raises Exception on failure.
    """
    ext = os.path.splitext(file_url)[1].lower()

    if ext == ".pdf":
        return _parse_pdf(file_url)
    elif ext in (".xlsx", ".xls"):
        return _parse_excel(file_url)
    elif ext == ".docx":
        return _parse_docx(file_url)
    else:
        raise ValueError(f"Unsupported file type: {ext}")


def _parse_pdf(file_url: str) -> str:
    import pdfplumber
    text_parts = []
    with pdfplumber.open(file_url) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
            # Also extract tables
            tables = page.extract_tables()
            for table in tables:
                for row in table:
                    if row:
                        text_parts.append(" | ".join(str(cell or "") for cell in row))
    return _truncate("\n".join(text_parts))


def _parse_excel(file_url: str) -> str:
    import openpyxl
    text_parts = []
    wb = openpyxl.load_workbook(file_url, data_only=True)
    for sheet_name in wb.sheetnames:
        sheet = wb[sheet_name]
        text_parts.append(f"--- Sheet: {sheet_name} ---")
        for row in sheet.iter_rows(values_only=True):
            row_text = " | ".join(str(cell or "") for cell in row)
            if row_text.strip(" |"):
                text_parts.append(row_text)
    return _truncate("\n".join(text_parts))


def _parse_docx(file_url: str) -> str:
    import docx
    doc = docx.Document(file_url)
    text_parts = []
    for para in doc.paragraphs:
        if para.text.strip():
            text_parts.append(para.text)
    for table in doc.tables:
        for row in table.rows:
            row_text = " | ".join(cell.text for cell in row.cells)
            if row_text.strip():
                text_parts.append(row_text)
    return _truncate("\n".join(text_parts))


def _truncate(text: str) -> str:
    if len(text) > MAX_CHARS:
        return text[:MAX_CHARS] + "\n[...truncated]"
    return text
```

**Verification:**
```bash
python -c "from app.lib.file_parser import parse_file; print('File parser loaded OK')"
```

---

## Step 7 — AI Client & Prompt Template

**Objective:** Create the OpenAI API wrapper and the extraction prompt.

**File to create — `backend/app/ai/__init__.py`:**
```python
# intentionally empty
```

**File to create — `backend/app/ai/client.py`:**
```python
import json
from openai import AsyncOpenAI
from app.config import get_settings

settings = get_settings()

client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)


async def call_extraction_ai(user_prompt: str) -> dict:
    """
    Call OpenAI for document extraction. Returns parsed JSON dict.
    Raises Exception on failure.
    """
    system_prompt = (
        "You are a construction project data extraction assistant. "
        "Given the following construction project documents, extract structured data. "
        "Return ONLY valid JSON — no markdown fences, no prose, no explanation."
    )

    response = await client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.1,
        response_format={"type": "json_object"},
        timeout=30.0,
    )

    content = response.choices[0].message.content
    return json.loads(content)
```

**File to create — `backend/app/ai/prompts.py`:**
```python
EXTRACTION_USER_PROMPT_TEMPLATE = """=== CONTRACT DOCUMENT ===
{contract_text}

=== SCHEDULE DOCUMENT ===
{schedule_text}

=== BOQ DOCUMENT ===
{boq_text}

=== BUDGET DOCUMENT ===
{budget_text}

Extract the following JSON structure:

{{
  "project_info": {{
    "contractor_name": "string",
    "start_date": "YYYY-MM-DD",
    "end_date": "YYYY-MM-DD",
    "total_budget": number,
    "notes": "string — any important contract terms, variations, or conditions"
  }},
  "wbs_phases": [
    {{
      "name": "string",
      "order": number,
      "duration_weeks": number,
      "budget": number,
      "start_offset_weeks": number
    }}
  ],
  "schedule_milestones": [
    {{
      "phase_name": "string — must match a wbs_phases name exactly",
      "period_type": "month or week",
      "period_label": "string — e.g. January 2027 or Week 5",
      "expected_percent_complete": number
    }}
  ]
}}

Rules:
- wbs_phases must be in chronological order
- start_offset_weeks is weeks from project start_date
- schedule_milestones should be grouped by phase
- If a document type is not provided or empty, leave that section as best effort
- Budget values should be numeric (no currency symbols)
- Dates in YYYY-MM-DD format
"""


def build_extraction_prompt(texts: dict[str, str]) -> str:
    """Build the user prompt from extracted document texts."""
    return EXTRACTION_USER_PROMPT_TEMPLATE.format(
        contract_text=texts.get("contract", "[Not provided]"),
        schedule_text=texts.get("schedule", "[Not provided]"),
        boq_text=texts.get("boq", "[Not provided]"),
        budget_text=texts.get("budget", "[Not provided]"),
    )
```

**Verification:**
```bash
python -c "from app.ai.client import call_extraction_ai; from app.ai.prompts import build_extraction_prompt; print('AI module loaded OK')"
```

---

## Step 8 — Document Service (Upload + List)

**Objective:** Build the business logic for uploading and listing documents.

**File to create — `backend/app/services/document.py`:**
```python
import os
from uuid import uuid4
from datetime import datetime, timezone
from fastapi import UploadFile, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.document import Document
from app.models.project_member import ProjectMember
from app.config import get_settings
from app.lib.storage import save_upload, delete_file

settings = get_settings()

ALLOWED_EXTENSIONS = {"pdf", "xlsx", "xls", "docx"}
ALLOWED_TYPES = {"contract", "schedule", "boq", "budget"}


async def upload_document(
    db: AsyncSession, project_id: str, user_id: str, doc_type: str, file: UploadFile
) -> Document:
    # Validate doc type
    if doc_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail=f"Invalid document type: {doc_type}")

    # Verify owner
    result = await db.execute(
        select(ProjectMember).where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == user_id,
            ProjectMember.role == "owner",
        )
    )
    if result.scalar_one_or_none() is None:
        raise HTTPException(status_code=403, detail="Only project owners can upload documents")

    # Validate file extension
    filename = file.filename or "file"
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"File type not allowed: .{ext}. Allowed: {', '.join(ALLOWED_EXTENSIONS)}")

    # Check file size
    content = await file.read()
    file_size = len(content)
    await file.seek(0)
    max_bytes = settings.MAX_FILE_SIZE_MB * 1024 * 1024
    if file_size > max_bytes:
        raise HTTPException(status_code=400, detail=f"File too large: {file_size} bytes. Max: {max_bytes} bytes")

    # Check if doc of same type already exists — replace it
    existing = await db.execute(
        select(Document).where(Document.project_id == project_id, Document.type == doc_type)
    )
    existing_doc = existing.scalar_one_or_none()
    if existing_doc:
        delete_file(existing_doc.file_url)
        await db.delete(existing_doc)
        await db.flush()

    # Save file to disk
    file_url, saved_size = await save_upload(project_id, doc_type, file)

    # Create DB record
    doc = Document(
        id=str(uuid4()),
        project_id=project_id,
        type=doc_type,
        file_url=file_url,
        file_name=filename,
        file_size=saved_size,
        uploaded_by=user_id,
        extraction_status="pending",
        created_at=datetime.now(timezone.utc),
    )
    db.add(doc)
    await db.flush()
    return doc


async def list_documents(db: AsyncSession, project_id: str) -> list[dict]:
    """List all documents for a project. Returns all 4 type slots (null if not uploaded)."""
    result = await db.execute(
        select(Document).where(Document.project_id == project_id)
    )
    docs = {doc.type: doc for doc in result.scalars().all()}

    output = []
    for doc_type in ALLOWED_TYPES:
        doc = docs.get(doc_type)
        if doc:
            output.append({
                "id": doc.id,
                "type": doc.type,
                "file_name": doc.file_name,
                "file_size": doc.file_size,
                "extraction_status": doc.extraction_status,
                "extraction_error": doc.extraction_error,
                "uploaded_by": doc.uploaded_by,
                "created_at": doc.created_at,
            })
        else:
            output.append({
                "id": None,
                "type": doc_type,
                "file_name": None,
                "file_size": None,
                "extraction_status": None,
                "extraction_error": None,
                "uploaded_by": None,
                "created_at": None,
            })
    return output
```

**Verification:**
```bash
python -c "from app.services.document import upload_document, list_documents; print('Document service loaded OK')"
```

---

## Step 9 — Document Schemas

**Objective:** Define request/response schemas for document endpoints.

**File to create — `backend/app/schemas/document.py`:**
```python
from pydantic import BaseModel
from datetime import datetime


class DocumentResponse(BaseModel):
    id: str | None
    type: str
    file_name: str | None
    file_size: int | None
    extraction_status: str | None
    extraction_error: str | None
    uploaded_by: str | None
    created_at: datetime | None

    model_config = {"from_attributes": True}
```

---

## Step 10 — Document Router

**Objective:** Build the 2 document endpoints (upload + list).

**File to create — `backend/app/routers/documents.py`:**
```python
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.user import User
from app.middleware.auth import get_current_user
from app.schemas.document import DocumentResponse
from app.services.document import upload_document, list_documents

router = APIRouter(prefix="/projects/{project_id}/documents", tags=["documents"])


@router.post("", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload(
    project_id: str,
    file: UploadFile = File(...),
    type: str = Form(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    doc = await upload_document(db, project_id=project_id, user_id=current_user.id, doc_type=type, file=file)
    return doc


@router.get("", response_model=list[DocumentResponse])
async def list_docs(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await list_documents(db, project_id=project_id)
```

**File to edit — `backend/app/main.py`:** Add the documents router import and registration. Replace its entire contents with:
```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import auth, projects, documents

app = FastAPI(
    title="Sitesense API",
    description="AI-powered construction project intelligence platform",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(documents.router)


@app.get("/health")
async def health_check():
    return {"status": "ok"}
```

**Verification — restart server and check Swagger:**
```bash
cd backend
uvicorn app.main:app --reload --port 8000
```
Open `http://localhost:8000/docs` — you should see new document endpoints (`POST /projects/{id}/documents`, `GET /projects/{id}/documents`).

---

## Step 11 — Extraction Service

**Objective:** Build the service that orchestrates: parse files → build prompt → call AI → save results.

**File to create — `backend/app/services/extraction.py`:**
```python
from uuid import uuid4
from datetime import datetime, timezone
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from app.models.document import Document
from app.models.project_extraction import ProjectExtraction
from app.models.wbs_phase import WbsPhase
from app.models.schedule_milestone import ScheduleMilestone
from app.models.project_member import ProjectMember
from app.lib.file_parser import parse_file
from app.ai.client import call_extraction_ai
from app.ai.prompts import build_extraction_prompt


async def check_owner(db: AsyncSession, project_id: str, user_id: str) -> None:
    result = await db.execute(
        select(ProjectMember).where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == user_id,
            ProjectMember.role == "owner",
        )
    )
    if result.scalar_one_or_none() is None:
        raise HTTPException(status_code=403, detail="Only project owners can perform this action")


async def run_extraction(db: AsyncSession, project_id: str) -> dict:
    """
    Run AI extraction on all pending documents for a project.
    Returns { success, extraction_id, error? }
    """
    # 1. Fetch pending documents
    result = await db.execute(
        select(Document).where(
            Document.project_id == project_id,
            Document.extraction_status == "pending",
        )
    )
    pending_docs = result.scalars().all()

    if not pending_docs:
        raise HTTPException(status_code=400, detail="No documents with pending status")

    # Check no extraction is already processing
    for doc in pending_docs:
        if doc.extraction_status == "processing":
            raise HTTPException(status_code=409, detail="Extraction already in progress")

    # 2. Mark docs as processing
    for doc in pending_docs:
        doc.extraction_status = "processing"

    # 3. Parse each document to text
    texts = {}
    for doc in pending_docs:
        try:
            text = parse_file(doc.file_url)
            texts[doc.type] = text
        except Exception as e:
            doc.extraction_status = "failed"
            doc.extraction_error = str(e)[:500]

    if not texts:
        # All docs failed to parse
        await db.flush()
        raise HTTPException(status_code=400, detail="All documents failed to parse")

    # 4. Build prompt and call AI
    try:
        prompt = build_extraction_prompt(texts)
        raw_output = await call_extraction_ai(prompt)
    except Exception as e:
        # Mark all processing docs as failed
        for doc in pending_docs:
            if doc.extraction_status == "processing":
                doc.extraction_status = "failed"
                doc.extraction_error = f"AI extraction failed: {str(e)[:200]}"
        await db.flush()
        raise HTTPException(status_code=503, detail=f"AI extraction failed: {str(e)[:200]}")

    # 5. Validate output structure
    project_info = raw_output.get("project_info", {})
    wbs_phases_raw = raw_output.get("wbs_phases", [])
    milestones_raw = raw_output.get("schedule_milestones", [])

    if not wbs_phases_raw:
        for doc in pending_docs:
            if doc.extraction_status == "processing":
                doc.extraction_status = "failed"
                doc.extraction_error = "AI returned no WBS phases"
        await db.flush()
        raise HTTPException(status_code=400, detail="AI extraction returned no WBS phases — please try again or enter manually")

    # 6. Delete any existing extraction for this project (overwrite)
    existing_ext = await db.execute(
        select(ProjectExtraction).where(ProjectExtraction.project_id == project_id)
    )
    existing = existing_ext.scalar_one_or_none()
    if existing:
        # Delete existing phases and milestones
        await db.execute(delete(WbsPhase).where(WbsPhase.extraction_id == existing.id))
        await db.execute(delete(ScheduleMilestone).where(ScheduleMilestone.project_id == project_id))
        await db.delete(existing)
        await db.flush()

    # 7. Save extraction record
    extraction = ProjectExtraction(
        id=str(uuid4()),
        project_id=project_id,
        raw_ai_output=raw_output,
        extracted_project_info=project_info,
        extraction_model="gpt-4o",
        status="draft",
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    db.add(extraction)
    await db.flush()

    # 8. Save WBS phases — build name→id map for milestone linking
    phase_name_to_id = {}
    for i, phase_data in enumerate(wbs_phases_raw):
        phase = WbsPhase(
            id=str(uuid4()),
            project_id=project_id,
            extraction_id=extraction.id,
            name=phase_data.get("name", f"Phase {i+1}"),
            order_index=i,
            planned_duration_weeks=phase_data.get("duration_weeks", 4),
            planned_budget=float(phase_data.get("budget", 0)),
            planned_start_offset_weeks=phase_data.get("start_offset_weeks", 0),
            status="draft",
            created_at=datetime.now(timezone.utc),
        )
        db.add(phase)
        await db.flush()
        phase_name_to_id[phase.name.lower().strip()] = phase.id

    # 9. Save milestones
    for mile_data in milestones_raw:
        phase_name = mile_data.get("phase_name", "").lower().strip()
        wbs_phase_id = phase_name_to_id.get(phase_name)
        if not wbs_phase_id:
            # Try fuzzy match — find first phase that contains the name
            for pname, pid in phase_name_to_id.items():
                if phase_name in pname or pname in phase_name:
                    wbs_phase_id = pid
                    break
        if not wbs_phase_id:
            continue  # skip milestone if phase not found

        milestone = ScheduleMilestone(
            id=str(uuid4()),
            project_id=project_id,
            wbs_phase_id=wbs_phase_id,
            title=mile_data.get("title", "Milestone"),
            period_type=mile_data.get("period_type", "month"),
            period_label=mile_data.get("period_label", ""),
            expected_percent_complete=float(mile_data.get("expected_percent_complete", 0)),
            status="draft",
            created_at=datetime.now(timezone.utc),
        )
        db.add(milestone)

    # 10. Mark successfully processed docs as done
    for doc in pending_docs:
        if doc.extraction_status == "processing":
            doc.extraction_status = "done"

    await db.flush()
    return {"success": True, "extraction_id": extraction.id}


async def get_extraction(db: AsyncSession, project_id: str) -> dict | None:
    """Get the current extraction (draft) with phases and milestones."""
    result = await db.execute(
        select(ProjectExtraction).where(ProjectExtraction.project_id == project_id)
    )
    extraction = result.scalar_one_or_none()
    if extraction is None:
        return None

    # Get phases
    phases_result = await db.execute(
        select(WbsPhase).where(WbsPhase.project_id == project_id).order_by(WbsPhase.order_index)
    )
    phases = phases_result.scalars().all()

    # Get milestones
    miles_result = await db.execute(
        select(ScheduleMilestone).where(ScheduleMilestone.project_id == project_id)
    )
    milestones = miles_result.scalars().all()

    return {
        "id": extraction.id,
        "project_id": extraction.project_id,
        "status": extraction.status,
        "extracted_project_info": extraction.extracted_project_info,
        "wbs_phases": [
            {
                "id": p.id,
                "name": p.name,
                "order_index": p.order_index,
                "planned_duration_weeks": p.planned_duration_weeks,
                "planned_budget": float(p.planned_budget),
                "planned_start_offset_weeks": p.planned_start_offset_weeks,
                "status": p.status,
            }
            for p in phases
        ],
        "schedule_milestones": [
            {
                "id": m.id,
                "wbs_phase_id": m.wbs_phase_id,
                "title": m.title,
                "period_type": m.period_type,
                "period_label": m.period_label,
                "expected_percent_complete": float(m.expected_percent_complete),
                "status": m.status,
            }
            for m in milestones
        ],
        "raw_ai_output": extraction.raw_ai_output,
        "extraction_model": extraction.extraction_model,
        "created_at": extraction.created_at,
        "updated_at": extraction.updated_at,
    }


async def update_extraction(
    db: AsyncSession, project_id: str, data: dict
) -> dict:
    """Full replacement update of extraction data (phases + milestones)."""
    # Check baseline not locked
    from app.models.baseline import Baseline
    baseline_result = await db.execute(
        select(Baseline).where(Baseline.project_id == project_id)
    )
    if baseline_result.scalar_one_or_none() is not None:
        raise HTTPException(status_code=400, detail="Cannot edit extraction after baseline is locked")

    # Get extraction
    ext_result = await db.execute(
        select(ProjectExtraction).where(ProjectExtraction.project_id == project_id)
    )
    extraction = ext_result.scalar_one_or_none()
    if extraction is None:
        raise HTTPException(status_code=404, detail="No extraction found for this project")

    # Update project info
    if "extracted_project_info" in data:
        extraction.extracted_project_info = data["extracted_project_info"]
        extraction.updated_at = datetime.now(timezone.utc)

    # Full replacement of WBS phases
    if "wbs_phases" in data:
        # Delete existing
        await db.execute(delete(WbsPhase).where(WbsPhase.project_id == project_id))
        await db.flush()

        phase_name_to_id = {}
        for i, phase_data in enumerate(data["wbs_phases"]):
            phase = WbsPhase(
                id=phase_data.get("id") or str(uuid4()),
                project_id=project_id,
                extraction_id=extraction.id,
                name=phase_data.get("name", f"Phase {i+1}"),
                order_index=i,
                planned_duration_weeks=phase_data.get("planned_duration_weeks", 4),
                planned_budget=float(phase_data.get("planned_budget", 0)),
                planned_start_offset_weeks=phase_data.get("planned_start_offset_weeks", 0),
                status="draft",
                created_at=datetime.now(timezone.utc),
            )
            db.add(phase)
            await db.flush()
            phase_name_to_id[phase.name.lower().strip()] = phase.id

    # Full replacement of milestones
    if "schedule_milestones" in data:
        await db.execute(delete(ScheduleMilestone).where(ScheduleMilestone.project_id == project_id))
        await db.flush()

        for mile_data in data["schedule_milestones"]:
            phase_name = mile_data.get("wbs_phase_id", "")
            # Try to find phase by ID first, then by name
            wbs_phase_id = phase_name_to_id.get(phase_name.lower().strip(), phase_name)

            milestone = ScheduleMilestone(
                id=mile_data.get("id") or str(uuid4()),
                project_id=project_id,
                wbs_phase_id=wbs_phase_id,
                title=mile_data.get("title", "Milestone"),
                period_type=mile_data.get("period_type", "month"),
                period_label=mile_data.get("period_label", ""),
                expected_percent_complete=float(mile_data.get("expected_percent_complete", 0)),
                status="draft",
                created_at=datetime.now(timezone.utc),
            )
            db.add(milestone)

    await db.flush()
    return {"message": "Extraction updated", "extraction_id": extraction.id}
```

**Verification:**
```bash
python -c "from app.services.extraction import run_extraction, get_extraction, update_extraction, check_owner; print('Extraction service loaded OK')"
```

---

## Step 12 — Extraction Schemas

**Objective:** Define request/response schemas for extraction endpoints.

**File to create — `backend/app/schemas/extraction.py`:**
```python
from pydantic import BaseModel
from datetime import datetime


class ExtractionPhaseInput(BaseModel):
    id: str | None = None
    name: str
    planned_duration_weeks: int
    planned_budget: float
    planned_start_offset_weeks: int


class ExtractionMilestoneInput(BaseModel):
    id: str | None = None
    wbs_phase_id: str
    title: str
    period_type: str
    period_label: str
    expected_percent_complete: float


class ExtractionUpdateInput(BaseModel):
    extracted_project_info: dict | None = None
    wbs_phases: list[ExtractionPhaseInput] | None = None
    schedule_milestones: list[ExtractionMilestoneInput] | None = None
```

---

## Step 13 — Baseline Service

**Objective:** Build the service that locks the baseline (makes data immutable).

**File to create — `backend/app/services/baseline.py`:**
```python
from uuid import uuid4
from datetime import datetime, timezone
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from app.models.baseline import Baseline
from app.models.project_extraction import ProjectExtraction
from app.models.wbs_phase import WbsPhase
from app.models.schedule_milestone import ScheduleMilestone
from app.models.project import Project


async def lock_baseline(db: AsyncSession, project_id: str, user_id: str) -> dict:
    """
    Lock the baseline: create baseline record, flip all drafts to baseline, update project status.
    """
    # Check no baseline exists
    existing = await db.execute(select(Baseline).where(Baseline.project_id == project_id))
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(status_code=400, detail="Baseline already locked for this project")

    # Check extraction exists
    ext_result = await db.execute(select(ProjectExtraction).where(ProjectExtraction.project_id == project_id))
    extraction = ext_result.scalar_one_or_none()
    if extraction is None:
        raise HTTPException(status_code=400, detail="No extraction data to lock")

    now = datetime.now(timezone.utc)

    # Create baseline
    baseline = Baseline(
        id=str(uuid4()),
        project_id=project_id,
        locked_at=now,
        locked_by=user_id,
        created_at=now,
    )
    db.add(baseline)

    # Flip WBS phases
    await db.execute(
        update(WbsPhase).where(WbsPhase.project_id == project_id).values(status="baseline")
    )

    # Flip milestones
    await db.execute(
        update(ScheduleMilestone).where(ScheduleMilestone.project_id == project_id).values(status="baseline")
    )

    # Update project status
    await db.execute(
        update(Project).where(Project.id == project_id).values(status="active")
    )

    await db.flush()

    # Count locked items
    phases_result = await db.execute(
        select(WbsPhase).where(WbsPhase.project_id == project_id, WbsPhase.status == "baseline")
    )
    phases_count = len(phases_result.scalars().all())

    miles_result = await db.execute(
        select(ScheduleMilestone).where(ScheduleMilestone.project_id == project_id, ScheduleMilestone.status == "baseline")
    )
    miles_count = len(miles_result.scalars().all())

    return {
        "message": "Baseline locked successfully",
        "baseline": {
            "id": baseline.id,
            "project_id": baseline.project_id,
            "locked_at": baseline.locked_at.isoformat(),
            "locked_by": baseline.locked_by,
        },
        "phases_locked": phases_count,
        "milestones_locked": miles_count,
    }


async def get_baseline(db: AsyncSession, project_id: str) -> dict | None:
    """Get the locked baseline with enriched data."""
    # Get baseline
    result = await db.execute(select(Baseline).where(Baseline.project_id == project_id))
    baseline = result.scalar_one_or_none()
    if baseline is None:
        return None

    # Get extraction for project info
    ext_result = await db.execute(select(ProjectExtraction).where(ProjectExtraction.project_id == project_id))
    extraction = ext_result.scalar_one_or_none()

    # Get phases
    phases_result = await db.execute(
        select(WbsPhase).where(WbsPhase.project_id == project_id).order_by(WbsPhase.order_index)
    )
    phases = phases_result.scalars().all()

    # Get milestones
    miles_result = await db.execute(
        select(ScheduleMilestone).where(ScheduleMilestone.project_id == project_id)
    )
    milestones = miles_result.scalars().all()

    # Compute planned dates from project start_date
    project_info = extraction.extracted_project_info if extraction else {}
    start_date_str = project_info.get("start_date")
    start_date = None
    if start_date_str:
        from datetime import date as date_type
        try:
            start_date = date_type.fromisoformat(start_date_str)
        except (ValueError, TypeError):
            pass

    def compute_dates(offset_weeks: int, duration_weeks: int):
        if start_date is None:
            return None, None
        from datetime import timedelta
        ps = start_date + timedelta(weeks=offset_weeks)
        pe = ps + timedelta(weeks=duration_weeks) - timedelta(days=1)
        return ps.isoformat(), pe.isoformat()

    # Get locked_by name
    from app.models.user import User
    user_result = await db.execute(select(User).where(User.id == baseline.locked_by))
    locked_user = user_result.scalar_one_or_none()
    locked_by_name = locked_user.name if locked_user else "Unknown"

    return {
        "id": baseline.id,
        "project_id": baseline.project_id,
        "locked_at": baseline.locked_at.isoformat(),
        "locked_by": baseline.locked_by,
        "locked_by_name": locked_by_name,
        "project_info": project_info,
        "wbs_phases": [
            {
                "id": p.id,
                "name": p.name,
                "order_index": p.order_index,
                "planned_duration_weeks": p.planned_duration_weeks,
                "planned_budget": float(p.planned_budget),
                "planned_start_offset_weeks": p.planned_start_offset_weeks,
                "planned_start_date": compute_dates(p.planned_start_offset_weeks, p.planned_duration_weeks)[0],
                "planned_end_date": compute_dates(p.planned_start_offset_weeks, p.planned_duration_weeks)[1],
            }
            for p in phases
        ],
        "schedule_milestones": [
            {
                "id": m.id,
                "wbs_phase_id": m.wbs_phase_id,
                "title": m.title,
                "period_type": m.period_type,
                "period_label": m.period_label,
                "expected_percent_complete": float(m.expected_percent_complete),
            }
            for m in milestones
        ],
    }
```

**Verification:**
```bash
python -c "from app.services.baseline import lock_baseline, get_baseline; print('Baseline service loaded OK')"
```

---

## Step 14 — Add Extraction & Baseline Endpoints to Projects Router

**Objective:** Add 4 new endpoints to the projects router: extract, GET extraction, PUT extraction, lock baseline, GET baseline.

**File to edit — `backend/app/routers/projects.py`:** Add these imports at the top (keep all existing code, just add new imports):
```python
from app.services.extraction import run_extraction, get_extraction, update_extraction, check_owner
from app.services.baseline import lock_baseline as lock_baseline_service, get_baseline
from app.schemas.extraction import ExtractionUpdateInput
```

**Then add these 5 new route functions at the bottom of the same file** (after the existing `get_members` function):

```python
@router.post("/{project_id}/documents/extract")
async def extract(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await check_owner(db, project_id=project_id, user_id=current_user.id)
    result = await run_extraction(db, project_id=project_id)
    return result


@router.get("/{project_id}/extraction")
async def get_extraction_route(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await get_extraction(db, project_id=project_id)
    if result is None:
        raise HTTPException(status_code=404, detail="No extraction found for this project")
    return result


@router.put("/{project_id}/extraction")
async def update_extraction_route(
    project_id: str,
    data: ExtractionUpdateInput,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await check_owner(db, project_id=project_id, user_id=current_user.id)
    result = await update_extraction(db, project_id=project_id, data=data.model_dump())
    return result


@router.post("/{project_id}/baseline")
async def lock_baseline_route(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await check_owner(db, project_id=project_id, user_id=current_user.id)
    result = await lock_baseline_service(db, project_id=project_id, user_id=current_user.id)
    return result


@router.get("/{project_id}/baseline")
async def get_baseline_route(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await get_baseline(db, project_id=project_id)
    if result is None:
        raise HTTPException(status_code=404, detail="No baseline locked for this project")
    return result
```

**Verification — restart server:**
```bash
cd backend
uvicorn app.main:app --reload --port 8000
```
Open `http://localhost:8000/docs` — you should now see all 15 endpoints (8 from Phase 1 + 2 documents + 5 extraction/baseline).

---

## Step 15 — Update Seed Script

**Objective:** Add pre-seeded extraction data so the frontend can immediately show a dashboard without running live AI extraction.

**File to edit — `backend/seed.py`:** Replace its entire contents with:
```python
"""
Run: python seed.py
Creates demo users, project, and extraction data for hackathon demo.
Idempotent: safe to run multiple times.
"""
import asyncio
from uuid import uuid4
from datetime import datetime, timezone, date, timedelta
from app.database import async_session
from app.models.user import User
from app.models.project import Project
from app.models.project_member import ProjectMember
from app.models.project_extraction import ProjectExtraction
from app.models.wbs_phase import WbsPhase
from app.models.schedule_milestone import ScheduleMilestone
from app.models.baseline import Baseline
from app.services.auth import hash_password


SEED_USER_PASSWORD = "pass123"


async def seed():
    async with async_session() as db:
        from sqlalchemy import select

        # Check if already seeded
        result = await db.execute(select(User).where(User.email == "owner@demo.com"))
        if result.scalar_one_or_none() is not None:
            print("Database already seeded. Skipping.")
            return

        now = datetime.now(timezone.utc)
        project_start = date(2026, 8, 1)

        # ── Users ──
        owner = User(id=str(uuid4()), name="John Owner", email="owner@demo.com",
                     password_hash=hash_password(SEED_USER_PASSWORD), role="owner", created_at=now)
        contributor = User(id=str(uuid4()), name="Jane Contributor", email="site@demo.com",
                          password_hash=hash_password(SEED_USER_PASSWORD), role="contributor", created_at=now)
        db.add_all([owner, contributor])

        # ── Project ──
        project = Project(id=str(uuid4()), owner_id=owner.id, name="Skyline Tower Complex",
                         location="Dubai, UAE", budget=25000000, duration_months=18,
                         status="active", created_at=now)  # "active" because baseline is locked
        db.add(project)

        # ── Members ──
        db.add_all([
            ProjectMember(id=str(uuid4()), project_id=project.id, user_id=owner.id, role="owner", created_at=now),
            ProjectMember(id=str(uuid4()), project_id=project.id, user_id=contributor.id, role="contributor", created_at=now),
        ])

        # ── Extraction ──
        extraction = ProjectExtraction(
            id=str(uuid4()), project_id=project.id,
            raw_ai_output={"_demo": True},
            extracted_project_info={
                "contractor_name": "BuildRight Construction LLC",
                "start_date": "2026-08-01",
                "end_date": "2028-02-01",
                "total_budget": 25000000,
                "notes": "Contract signed 15 June 2026. Mobilization period: 2 weeks.",
            },
            extraction_model="gpt-4o", status="draft", created_at=now, updated_at=now,
        )
        db.add(extraction)

        # ── WBS Phases ──
        phases_data = [
            ("Site Preparation & Mobilization", 0, 3, 750000, 0),
            ("Foundation Works", 1, 8, 3200000, 3),
            ("Structural Frame", 2, 16, 8500000, 11),
            ("MEP Rough-In", 3, 12, 4000000, 27),
            ("Finishing & Handover", 4, 10, 2500000, 39),
        ]
        phase_ids = {}
        for name, idx, duration, budget, offset in phases_data:
            pid = str(uuid4())
            phase_ids[name] = pid
            db.add(WbsPhase(
                id=pid, project_id=project.id, extraction_id=extraction.id,
                name=name, order_index=idx, planned_duration_weeks=duration,
                planned_budget=budget, planned_start_offset_weeks=offset,
                status="baseline", created_at=now,
            ))

        # ── Milestones ──
        milestones_data = [
            ("Site Preparation & Mobilization", "Mobilization Complete", "month", "August 2026", 100),
            ("Foundation Works", "Piling Complete", "month", "September 2026", 40),
            ("Foundation Works", "Foundation Poured", "month", "October 2026", 80),
            ("Foundation Works", "Foundation Complete", "month", "October 2026", 100),
            ("Structural Frame", "Ground Floor Slab", "month", "November 2026", 25),
            ("Structural Frame", "Steel Erection Complete", "month", "January 2027", 60),
            ("Structural Frame", "Structural Frame Complete", "month", "March 2027", 100),
            ("MEP Rough-In", "MEP Rough-In Start", "month", "April 2027", 10),
            ("MEP Rough-In", "MEP 50% Complete", "month", "May 2027", 50),
            ("MEP Rough-In", "MEP Rough-In Complete", "month", "June 2027", 100),
            ("Finishing & Handover", "Interior Finishing Start", "month", "July 2027", 20),
            ("Finishing & Handover", "Handover Complete", "month", "February 2028", 100),
        ]
        for phase_name, title, ptype, plabel, pct in milestones_data:
            db.add(ScheduleMilestone(
                id=str(uuid4()), project_id=project.id, wbs_phase_id=phase_ids[phase_name],
                title=title, period_type=ptype, period_label=plabel,
                expected_percent_complete=pct, status="baseline", created_at=now,
            ))

        # ── Baseline ──
        db.add(Baseline(
            id=str(uuid4()), project_id=project.id,
            locked_at=now, locked_by=owner.id, created_at=now,
        ))

        await db.commit()
        print("Seeded successfully:")
        print(f"  Owner:       owner@demo.com / {SEED_USER_PASSWORD} (id={owner.id})")
        print(f"  Contributor: site@demo.com  / {SEED_USER_PASSWORD} (id={contributor.id})")
        print(f"  Project:     Skyline Tower Complex (id={project.id})")
        print(f"  Baseline:    LOCKED with 5 phases, 12 milestones")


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
  Baseline:    LOCKED with 5 phases, 12 milestones
```

---

## Step 16 — End-to-End Manual Test

**Objective:** Confirm every new endpoint works against the running server.

Make sure the server is running (`uvicorn app.main:app --reload --port 8000`). Use the seed data or register fresh.

```bash
# ── PREP: Login as owner ──
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"owner@demo.com","password":"pass123"}'
# → SAVE access_token as $OWNER_TOKEN, and project id from seed output as $PROJECT_ID

# ── 1. Upload contract document ──
curl -X POST http://localhost:8000/projects/$PROJECT_ID/documents \
  -H "Authorization: Bearer $OWNER_TOKEN" \
  -F "file=@path/to/contract.pdf" \
  -F "type=contract"
# → Expect 201, extraction_status: "pending"

# ── 2. Upload schedule document ──
curl -X POST http://localhost:8000/projects/$PROJECT_ID/documents \
  -H "Authorization: Bearer $OWNER_TOKEN" \
  -F "file=@path/to/schedule.xlsx" \
  -F "type=schedule"
# → Expect 201

# ── 3. List documents ──
curl http://localhost:8000/projects/$PROJECT_ID/documents \
  -H "Authorization: Bearer $OWNER_TOKEN"
# → Expect 200, 4 slots (2 uploaded, 2 null)

# ── 4. Trigger extraction (needs real OpenAI key + real docs) ──
curl -X POST http://localhost:8000/projects/$PROJECT_ID/documents/extract \
  -H "Authorization: Bearer $OWNER_TOKEN"
# → Expect 200 with extraction_id

# ── 5. Get extraction ──
curl http://localhost:8000/projects/$PROJECT_ID/extraction \
  -H "Authorization: Bearer $OWNER_TOKEN"
# → Expect 200, draft extraction with phases + milestones

# ── 6. Edit extraction (change a phase budget) ──
curl -X PUT http://localhost:8000/projects/$PROJECT_ID/extraction \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $OWNER_TOKEN" \
  -d '{
    "extracted_project_info": {"contractor_name": "BuildRight Construction LLC", "total_budget": 25000000},
    "wbs_phases": [
      {"name": "Site Prep", "planned_duration_weeks": 3, "planned_budget": 800000, "planned_start_offset_weeks": 0}
    ],
    "schedule_milestones": [
      {"wbs_phase_id": "Site Prep", "title": "Mobilization Done", "period_type": "month", "period_label": "August 2026", "expected_percent_complete": 100}
    ]
  }'
# → Expect 200

# ── 7. If baseline not yet locked: lock it ──
curl -X POST http://localhost:8000/projects/$PROJECT_ID/baseline \
  -H "Authorization: Bearer $OWNER_TOKEN"
# → Expect 200, phases_locked: N, milestones_locked: N

# ── 8. Get baseline ──
curl http://localhost:8000/projects/$PROJECT_ID/baseline \
  -H "Authorization: Bearer $OWNER_TOKEN"
# → Expect 200, full baseline with computed dates

# ── 9. Try editing extraction AFTER lock (should fail) ──
curl -X PUT http://localhost:8000/projects/$PROJECT_ID/extraction \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $OWNER_TOKEN" \
  -d '{"extracted_project_info": {"notes": "test"}}'
# → Expect 400 "Cannot edit extraction after baseline is locked"

# ── 10. Contributor cannot upload ──
# Login as contributor first, then:
curl -X POST http://localhost:8000/projects/$PROJECT_ID/documents \
  -H "Authorization: Bearer $CONTRIB_TOKEN" \
  -F "file=@test.pdf" \
  -F "type=contract"
# → Expect 403

# ── 11. Contributor CAN view documents, extraction, baseline ──
curl http://localhost:8000/projects/$PROJECT_ID/documents \
  -H "Authorization: Bearer $CONTRIB_TOKEN"
# → Expect 200

curl http://localhost:8000/projects/$PROJECT_ID/baseline \
  -H "Authorization: Bearer $CONTRIB_TOKEN"
# → Expect 200
```

---

## Checklist Before Moving to Phase 3

- [ ] All 5 new tables created (documents, project_extractions, wbs_phases, schedule_milestones, baselines)
- [ ] Upload document works (saves file to disk, creates DB record, extraction_status='pending')
- [ ] Upload replaces existing document of same type
- [ ] List documents returns all 4 type slots
- [ ] Extraction endpoint parses files + calls AI + saves phases/milestones as draft
- [ ] Get extraction returns full draft data
- [ ] Update extraction replaces phases/milestones correctly
- [ ] Update extraction blocked after baseline is locked
- [ ] Lock baseline creates record, flips all statuses to 'baseline', updates project to 'active'
- [ ] Get baseline returns enriched data with computed dates
- [ ] Owner-only enforcement on upload, extract, edit, lock
- [ ] Contributor can read (documents, extraction, baseline) but not write
- [ ] Seed script works and pre-populates demo data
- [ ] OpenAPI docs at `http://localhost:8000/docs` shows all 15 endpoints
