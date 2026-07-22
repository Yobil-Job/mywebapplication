from pydantic import BaseModel, Field
from datetime import datetime


class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200, description="Project name", examples=["Skyline Tower Complex"])
    location: str | None = Field(default=None, description="Project location", examples=["Dubai, UAE"])
    budget: float | None = Field(default=None, ge=0, description="Total project budget", examples=[25000000])
    duration_months: int | None = Field(default=None, ge=1, description="Estimated duration in months", examples=[18])


class ProjectResponse(BaseModel):
    id: str = Field(..., description="Unique project ID (UUID)")
    owner_id: str = Field(..., description="ID of the project owner")
    name: str = Field(..., description="Project name")
    location: str | None = Field(default=None, description="Project location")
    budget: float | None = Field(default=None, description="Total project budget")
    duration_months: int | None = Field(default=None, description="Duration in months")
    status: str = Field(..., description="Project status: 'active', 'completed', or 'archived'")
    created_at: datetime = Field(..., description="Creation timestamp (UTC)")

    model_config = {"from_attributes": True}


class ProjectListItem(BaseModel):
    id: str = Field(..., description="Unique project ID (UUID)")
    name: str = Field(..., description="Project name")
    location: str | None = Field(default=None, description="Project location")
    budget: float | None = Field(default=None, description="Total project budget")
    duration_months: int | None = Field(default=None, description="Duration in months")
    status: str = Field(..., description="Project status")
    role: str = Field(..., description="Current user's role on this project ('owner' or 'contributor')")
    created_at: datetime = Field(..., description="Creation timestamp (UTC)")

    model_config = {"from_attributes": True}


class ProjectDetail(BaseModel):
    id: str = Field(..., description="Unique project ID (UUID)")
    owner_id: str = Field(..., description="ID of the project owner")
    name: str = Field(..., description="Project name")
    location: str | None = Field(default=None, description="Project location")
    budget: float | None = Field(default=None, description="Total project budget")
    duration_months: int | None = Field(default=None, description="Duration in months")
    status: str = Field(..., description="Project status")
    created_at: datetime = Field(..., description="Creation timestamp (UTC)")
    current_user_role: str = Field(..., description="Authenticated user's role on this project")
    member_count: int = Field(..., description="Number of project members")
