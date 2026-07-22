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
      "title": "string — descriptive milestone title extracted from schedule",
      "period_type": "month or week",
      "period_label": "string — e.g. January 2027 or Week 5",
      "expected_percent_complete": number
    }}
  ]
}}

Rules:
- wbs_phases must be in chronological order
- start_offset_weeks is weeks from project start_date
- SCHEDULE MILESTONES: Look at the SCHEDULE DOCUMENT carefully. Extract actual milestones, deadlines, and key dates from it. For each phase, create milestones that correspond to real schedule entries (e.g., "Foundation pour complete", "Structural steel topped out", "MEP rough-in complete"). If no schedule document is provided, generate reasonable milestones based on the WBS phases.
- Each milestone MUST have a descriptive "title" field that describes what is being achieved (e.g., "Foundation Complete", "Roofing Installed", "Final Inspection")
- schedule_milestones should be grouped by phase
- If a document type is not provided or empty, leave that section as best effort
- Budget values should be numeric (no currency symbols)
- Dates in YYYY-MM-DD format
"""


def build_extraction_prompt(texts: dict[str, str]) -> str:
    return EXTRACTION_USER_PROMPT_TEMPLATE.format(
        contract_text=texts.get("contract", "[Not provided]"),
        schedule_text=texts.get("schedule", "[Not provided]"),
        boq_text=texts.get("boq", "[Not provided]"),
        budget_text=texts.get("budget", "[Not provided]"),
    )
