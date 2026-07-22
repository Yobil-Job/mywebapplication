from pydantic import BaseModel, Field, field_validator
from datetime import datetime


class ReportCreate(BaseModel):
    wbs_phase_id: str = Field(..., description="ID of the WBS phase this report covers")
    period_label: str = Field(..., description="Reporting period label, e.g. 'Week 6' or 'July 2026'")
    completed_text: str = Field(default="", description="Description of work completed during this period")
    not_completed_text: str = Field(default="", description="Description of work not yet completed")
    reason_text: str = Field(default="", description="Reason for any delays or variances")
    reported_percent_complete: float = Field(..., ge=0, le=100, description="Estimated completion percentage (0-100)")

    @field_validator("reported_percent_complete")
    @classmethod
    def percent_in_range(cls, v: float) -> float:
        if v < 0 or v > 100:
            raise ValueError("reported_percent_complete must be between 0 and 100")
        return v

    @field_validator("period_label")
    @classmethod
    def period_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("period_label cannot be empty")
        return v.strip()


class ReportMediaResponse(BaseModel):
    id: str = Field(..., description="Media file ID")
    file_url: str = Field(..., description="Relative URL to access the file")
    file_name: str = Field(..., description="Original filename")
    file_size: int = Field(..., description="File size in bytes")
    media_type: str = Field(..., description="Media type: 'image' or 'video'")
    order_index: int = Field(..., description="Upload order within this report")
    uploaded_at: datetime = Field(..., description="Upload timestamp (UTC)")

    model_config = {"from_attributes": True}


class ReportListItem(BaseModel):
    id: str = Field(..., description="Report ID")
    project_id: str = Field(..., description="Project ID")
    wbs_phase_id: str = Field(..., description="WBS phase ID this report covers")
    wbs_phase_name: str = Field(..., description="Human-readable phase name")
    submitted_by: str = Field(..., description="User ID of the submitter")
    submitted_by_name: str = Field(..., description="Submitter's display name")
    period_label: str = Field(..., description="Reporting period")
    completed_text: str = Field(..., description="Work completed description")
    not_completed_text: str = Field(..., description="Work not completed description")
    reason_text: str = Field(..., description="Delay reason")
    reported_percent_complete: float = Field(..., description="Reported completion percentage")
    submitted_at: datetime = Field(..., description="Submission timestamp (UTC)")
    media_count: int = Field(..., description="Number of attached media files")
    media_thumbnails: list[str] = Field(..., description="URLs of up to 3 media thumbnails")

    model_config = {"from_attributes": True}


class ReportDetail(BaseModel):
    id: str = Field(..., description="Report ID")
    project_id: str = Field(..., description="Project ID")
    wbs_phase_id: str = Field(..., description="WBS phase ID this report covers")
    wbs_phase_name: str = Field(..., description="Human-readable phase name")
    submitted_by: str = Field(..., description="User ID of the submitter")
    submitted_by_name: str = Field(..., description="Submitter's display name")
    period_label: str = Field(..., description="Reporting period")
    completed_text: str = Field(..., description="Work completed description")
    not_completed_text: str = Field(..., description="Work not completed description")
    reason_text: str = Field(..., description="Delay reason")
    reported_percent_complete: float = Field(..., description="Reported completion percentage")
    submitted_at: datetime = Field(..., description="Submission timestamp (UTC)")
    media: list[ReportMediaResponse] = Field(..., description="All attached media files")

    model_config = {"from_attributes": True}
