from pydantic import BaseModel, Field
from datetime import datetime


class RiskAssessmentResponse(BaseModel):
    id: str | None = Field(default=None, description="Risk assessment ID (null for phases with no reports)")
    report_id: str | None = Field(default=None, description="ID of the progress report that triggered this analysis")
    project_id: str = Field(..., description="Project ID")
    wbs_phase_id: str = Field(..., description="WBS phase ID the report covers")
    wbs_phase_name: str = Field(..., description="Human-readable phase name")
    expected_percent: float | None = Field(default=None, description="Expected completion percentage based on schedule")
    reported_percent: float | None = Field(default=None, description="Reported completion percentage")
    variance: float | None = Field(default=None, description="Progress variance (expected - reported) in percentage points")
    consistency_flag: str | None = Field(default=None, description="Consistency verdict: 'consistent', 'inconsistent', or 'unknown'")
    consistency_note: str | None = Field(default=None, description="Explanation of consistency check result")
    risk_level: str | None = Field(default=None, description="Risk classification: 'low', 'medium', 'high', or null")
    risk_reason: str | None = Field(default=None, description="Why this risk level was assigned")
    recommended_action: str | None = Field(default=None, description="AI-recommended next step")
    cascading_impact: list[dict] | None = Field(default=None, description="Impact on downstream phases as a list of {phase_id, phase_name, note}")
    created_at: datetime | None = Field(default=None, description="Analysis timestamp (UTC)")

    model_config = {"from_attributes": True}


class RiskCreate(BaseModel):
    report_id: str = Field(..., description="Report ID to analyze")

    model_config = {"from_attributes": True}
