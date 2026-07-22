from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.user import User
from app.middleware.auth import get_current_user
from app.schemas.document import DocumentResponse
from app.services.document import upload_document, list_documents, delete_document

router = APIRouter(prefix="/projects/{project_id}/documents", tags=["documents"])


@router.post(
    "",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a document",
    description=(
        "Owner-only. Upload a project document (PDF, DOCX, or XLSX). "
        "Specify the document type as a form field: `contract`, `schedule`, `boq`, or `budget`. "
        "Each type can hold one document -- uploading to an occupied slot replaces the old file."
    ),
    responses={
        201: {"description": "Document uploaded"},
        400: {"description": "Invalid file type or not the owner"},
        403: {"description": "Only the owner can upload documents"},
    },
)
async def upload(
    project_id: str,
    file: UploadFile = File(..., description="The document file to upload"),
    type: str = Form(..., description="Document type: contract, schedule, boq, or budget"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    doc = await upload_document(db, project_id=project_id, user_id=current_user.id, doc_type=type, file=file)
    return doc


@router.get(
    "",
    response_model=list[DocumentResponse],
    summary="List project documents",
    description="Returns all 4 document slots (contract, schedule, boq, budget). Empty slots show null values.",
)
async def list_docs(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await list_documents(db, project_id=project_id)


@router.delete(
    "/{doc_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a document",
    description="Owner-only. Deletes the document and removes the file from storage.",
    responses={
        204: {"description": "Document deleted"},
        404: {"description": "Document not found"},
        403: {"description": "Only the owner can delete documents"},
    },
)
async def delete_doc(
    project_id: str,
    doc_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await delete_document(db, project_id=project_id, doc_id=doc_id, user_id=current_user.id)
    if result is None:
        raise HTTPException(status_code=404, detail="Document not found")
