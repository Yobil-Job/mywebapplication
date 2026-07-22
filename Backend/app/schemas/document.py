from pydantic import BaseModel, Field
from datetime import datetime


class DocumentResponse(BaseModel):
    id: str | None = Field(default=None, description="Document ID (null if slot is empty)")
    type: str = Field(..., description="Document type: 'contract', 'schedule', 'boq', or 'budget'")
    file_name: str | None = Field(default=None, description="Original filename")
    file_size: int | None = Field(default=None, description="File size in bytes")
    extraction_status: str | None = Field(default=None, description="Extraction status: 'pending', 'done', or 'error'")
    extraction_error: str | None = Field(default=None, description="Error message if extraction failed")
    uploaded_by: str | None = Field(default=None, description="User ID of the uploader")
    created_at: datetime | None = Field(default=None, description="Upload timestamp (UTC)")

    model_config = {"from_attributes": True}
