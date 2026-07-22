RISK_ANALYSIS_SYSTEM_PROMPT = """You are a construction project risk analysis assistant.
Given a progress report and baseline data, perform a consistency check and risk classification.
Return ONLY valid JSON — no markdown fences, no prose, no explanation."""

RISK_ANALYSIS_USER_PROMPT = """Analyze this construction progress report against the baseline plan.

PROJECT CONTEXT:
- Project: {project_name}
- Phase: {phase_name} (planned duration: {planned_duration_weeks} weeks, planned budget: ${planned_budget:,.0f})

BASELINE DATA:
- Expected percent complete at this date: {expected_percent}%
- Project start date: {start_date}
- Current date: {current_date}

PROGRESS REPORT:
- Reported percent complete: {reported_percent}%
- Variance from expected: {variance}% (negative = ahead of schedule, positive = behind schedule)
- Completed work: {completed_text}
- Not completed work: {not_completed_text}
- Reason for gaps: {reason_text}

Perform TWO tasks:

1. CONSISTENCY CHECK: Does the reported percentage plausibly match the described work?
   - If someone says 80% complete but describes only initial groundwork, that's inconsistent
   - If someone says 30% complete and describes partial work, that's consistent
   - Flag as "consistent" or "inconsistent" with a brief note

2. RISK CLASSIFICATION: Based on the variance and context, classify the risk level:
   - Negative variance (ahead of schedule) → likely "low" unless work quality is concerning
   - variance 0-10% → likely "low"
   - variance 10-25% → likely "medium"
   - variance > 25% → likely "high"
   - Consider if the reason text provides a valid explanation that might warrant a lower risk

Return this JSON structure:
{{
  "consistency_flag": "consistent" or "inconsistent",
  "consistency_note": "one line explaining the consistency check result",
  "risk_level": "low", "medium", or "high",
  "risk_reason": "1-2 sentences explaining why this risk level was assigned",
  "recommended_action": "1-2 sentences with a concrete next step for the project manager"
}}
"""
