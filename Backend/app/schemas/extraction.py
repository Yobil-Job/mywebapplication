from pydantic import BaseModel, Field
from datetime import datetime


class ExtractionPhaseInput(BaseModel):
    id: str | None = Field(default=None, description="Phase ID (null for new phases)")
    name: str = Field(..., description="Phase name, e.g. 'Foundation'")
    planned_duration_weeks: int = Field(..., description="Planned duration in weeks")
    planned_budget: float = Field(..., description="Planned budget allocation")
    planned_start_offset_weeks: int = Field(..., description="Weeks from project start")


class ExtractionMilestoneInput(BaseModel):
    id: str | None = Field(default=None, description="Milestone ID (null for new milestones)")
    wbs_phase_id: str = Field(..., description="Parent WBS phase ID")
    title: str = Field(..., description="Milestone title, e.g. 'Foundation Complete'")
    period_type: str = Field(..., description="Period type: 'month' or 'week'")
    period_label: str = Field(..., description="Period label, e.g. 'March 2026'")
    expected_percent_complete: float = Field(..., description="Expected completion percentage at this milestone")


class ExtractionUpdateInput(BaseModel):
    extracted_project_info: dict | None = Field(default=None, description="Updated project info (contractor, dates, budget)")
    wbs_phases: list[ExtractionPhaseInput] | None = Field(default=None, description="Updated WBS phases")
    schedule_milestones: list[ExtractionMilestoneInput] | None = Field(default=None, description="Updated schedule milestones")
