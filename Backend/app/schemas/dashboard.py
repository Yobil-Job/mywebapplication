from pydantic import BaseModel, Field


class DashboardCurrentPhase(BaseModel):
    name: str | None = Field(default=None, description="Name of the current WBS phase")
    order_index: int | None = Field(default=None, description="Phase order number")
    phase_x_of_y: str = Field(..., description="Human-readable position, e.g. 'Phase 2 of 9'")


class DashboardSummary(BaseModel):
    health_score: float | None = Field(default=None, description="Overall health score (0-100). Computed from risk assessments. 100 = perfect.")
    timeline_status: str = Field(..., description="Timeline status: 'On Track', 'At Risk', or 'Delayed'")
    timeline_color: str = Field(..., description="UI color for timeline: 'green', 'yellow', or 'red'")
    budget_status: str = Field(..., description="Budget status: 'Under', 'On Budget', or 'Over'")
    budget_color: str = Field(..., description="UI color for budget: 'green', 'yellow', or 'red'")
    current_phase: DashboardCurrentPhase | None = Field(default=None, description="Currently active phase")
    total_phases: int = Field(..., description="Total number of WBS phases")


class DashboardMilestone(BaseModel):
    id: str = Field(..., description="Milestone ID")
    title: str = Field(..., description="Milestone title")
    period_type: str = Field(..., description="Period type: 'month' or 'week'")
    period_label: str = Field(..., description="Period label, e.g. 'July 2026'")
    expected_percent_complete: float = Field(..., description="Expected completion percentage at this milestone")


class DashboardPhase(BaseModel):
    id: str = Field(..., description="WBS phase ID")
    name: str = Field(..., description="Phase name")
    order_index: int = Field(..., description="Phase order (0-based)")
    planned_duration_weeks: int = Field(..., description="Planned duration in weeks")
    planned_budget: float = Field(..., description="Planned budget allocation")
    planned_start_offset_weeks: int = Field(..., description="Weeks from project start")
    planned_start_date: str | None = Field(default=None, description="Computed start date (YYYY-MM-DD)")
    planned_end_date: str | None = Field(default=None, description="Computed end date (YYYY-MM-DD)")
    expected_percent: float = Field(..., description="Expected completion percentage based on today's date")
    is_current: bool = Field(..., description="Whether this is the currently active phase")
    milestones: list[DashboardMilestone] = Field(..., description="Schedule milestones for this phase")


class DashboardBudgetItem(BaseModel):
    phase_name: str = Field(..., description="Phase name")
    planned_budget: float = Field(..., description="Planned budget allocation")
    budget_percent: float = Field(..., description="Percentage of total budget")


class RiskSummaryItem(BaseModel):
    phase_id: str = Field(..., description="WBS phase ID")
    phase_name: str = Field(..., description="Phase name")
    risk_level: str | None = Field(default=None, description="Latest risk level: 'low', 'medium', 'high', or null if no reports")
    variance: float | None = Field(default=None, description="Progress variance (expected - reported) in percentage points")


class DashboardResponse(BaseModel):
    project_id: str = Field(..., description="Project ID")
    project_name: str = Field(..., description="Project name")
    has_baseline: bool = Field(..., description="Whether the project has a locked baseline")
    has_reports: bool = Field(..., description="Whether any progress reports exist")
    project_info: dict = Field(..., description="Extracted project info (contractor, dates, budget)")
    summary: DashboardSummary = Field(..., description="Key metrics and status indicators")
    phase_breakdown: list[DashboardPhase] = Field(..., description="All WBS phases with details")
    budget_breakdown: list[DashboardBudgetItem] = Field(..., description="Budget allocation per phase")
    risk_summary: list[RiskSummaryItem] = Field(..., description="Latest risk status per phase")
    total_planned_budget: float = Field(..., description="Sum of all phase budgets")
    computed_at: str = Field(..., description="Dashboard computation timestamp (UTC)")
