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
    if doc_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail=f"Invalid document type: {doc_type}")

    result = await db.execute(
        select(ProjectMember).where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == user_id,
            ProjectMember.role == "owner",
        )
    )
    if result.scalar_one_or_none() is None:
        raise HTTPException(status_code=403, detail="Only project owners can upload documents")

    filename = file.filename or "file"
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"File type not allowed: .{ext}. Allowed: {', '.join(ALLOWED_EXTENSIONS)}")

    content = await file.read()
    file_size = len(content)
    await file.seek(0)
    max_bytes = settings.MAX_FILE_SIZE_MB * 1024 * 1024
    if file_size > max_bytes:
        raise HTTPException(status_code=400, detail=f"File too large: {file_size} bytes. Max: {max_bytes} bytes")

    existing = await db.execute(
        select(Document).where(Document.project_id == project_id, Document.type == doc_type)
    )
    existing_doc = existing.scalar_one_or_none()
    if existing_doc:
        delete_file(existing_doc.file_url)
        await db.delete(existing_doc)
        await db.flush()

    file_url, saved_size = await save_upload(project_id, doc_type, file)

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


async def delete_document(
    db: AsyncSession, project_id: str, doc_id: str, user_id: str
) -> dict | None:
    result = await db.execute(
        select(ProjectMember).where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == user_id,
            ProjectMember.role == "owner",
        )
    )
    if result.scalar_one_or_none() is None:
        raise HTTPException(status_code=403, detail="Only project owners can delete documents")

    doc_result = await db.execute(
        select(Document).where(Document.id == doc_id, Document.project_id == project_id)
    )
    doc = doc_result.scalar_one_or_none()
    if doc is None:
        return None

    if doc.file_url:
        delete_file(doc.file_url)

    await db.delete(doc)
    await db.flush()
    return {"success": True}
