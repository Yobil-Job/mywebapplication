"""
MASTER DEMO SEEDER
Run: python seed_demo.py
Resets and re-seeds the ENTIRE database for a clean demo.
Use this right before presenting -- one command restores everything.

WARNING: This DELETES all existing data and re-creates it.
"""
import asyncio
from uuid import uuid4
from datetime import datetime, timezone, date
from sqlalchemy import text
from app.database import async_session, engine
from app.models.user import User
from app.models.project import Project
from app.models.project_member import ProjectMember
from app.models.document import Document
from app.models.project_extraction import ProjectExtraction
from app.models.wbs_phase import WbsPhase
from app.models.schedule_milestone import ScheduleMilestone
from app.models.baseline import Baseline
from app.models.progress_report import ProgressReport
from app.models.risk_assessment import RiskAssessment
from app.models.message import Message
from app.models.ai_conversation import AiConversation
from app.models.ai_message import AiMessage
from app.services.auth import hash_password

PASSWORD = "pass123"

TABLES_IN_ORDER = [
    "ai_messages",
    "ai_conversations",
    "messages",
    "risk_assessments",
    "report_media",
    "progress_reports",
    "schedule_milestones",
    "wbs_phases",
    "project_extractions",
    "baselines",
    "documents",
    "project_members",
    "projects",
    "users",
]


async def reset_and_seed():
    """Delete all data and re-seed from scratch."""
    async with engine.begin() as conn:
        await conn.execute(text("PRAGMA foreign_keys = OFF"))
        for table in TABLES_IN_ORDER:
            await conn.execute(text(f"DELETE FROM {table}"))
        await conn.execute(text("PRAGMA foreign_keys = ON"))

    async with async_session() as db:
        now = datetime.now(timezone.utc)

        # ══════════════════════════════════
        # USERS
        # ══════════════════════════════════
        owner = User(
            id=str(uuid4()), name="John Owner", email="owner@demo.com",
            password_hash=hash_password(PASSWORD), role="owner", created_at=now,
        )
        contributor = User(
            id=str(uuid4()), name="Jane Contributor", email="site@demo.com",
            password_hash=hash_password(PASSWORD), role="contributor", created_at=now,
        )
        db.add_all([owner, contributor])

        # ══════════════════════════════════
        # PROJECT
        # ══════════════════════════════════
        project = Project(
            id=str(uuid4()), owner_id=owner.id, name="Skyline Tower Complex",
            location="Dubai, UAE", budget=25000000, duration_months=18,
            status="active", created_at=now,
        )
        db.add(project)

        db.add_all([
            ProjectMember(id=str(uuid4()), project_id=project.id, user_id=owner.id, role="owner", created_at=now),
            ProjectMember(id=str(uuid4()), project_id=project.id, user_id=contributor.id, role="contributor", created_at=now),
        ])

        # ══════════════════════════════════
        # DOCUMENTS
        # ══════════════════════════════════
        doc_types = ["contract", "schedule", "boq", "budget"]
        for dt in doc_types:
            db.add(Document(
                id=str(uuid4()), project_id=project.id, type=dt,
                file_url=f"uploads/{project.id}/{dt}.pdf",
                file_name=f"{dt}.pdf", file_size=123456,
                uploaded_by=owner.id, extraction_status="done", created_at=now,
            ))

        # ══════════════════════════════════
        # EXTRACTION
        # ══════════════════════════════════
        extraction = ProjectExtraction(
            id=str(uuid4()), project_id=project.id,
            raw_ai_output={"_demo": True, "source": "seed_demo.py"},
            extracted_project_info={
                "contractor_name": "BuildRight Construction LLC",
                "start_date": "2026-08-01",
                "end_date": "2028-02-01",
                "total_budget": 25000000,
                "notes": "Contract signed 15 June 2026. Mobilization period: 2 weeks. Retention: 5%.",
            },
            extraction_model="gpt-4o", status="draft", created_at=now, updated_at=now,
        )
        db.add(extraction)
        await db.flush()

        # ══════════════════════════════════
        # WBS PHASES (9 phases)
        # ══════════════════════════════════
        phases_data = [
            ("Site Preparation & Excavation", 0, 4, 1200000, 0),
            ("Foundation & Substructure", 1, 6, 3500000, 4),
            ("Superstructure & Core", 2, 12, 7000000, 10),
            ("MEP Rough-In", 3, 10, 4500000, 18),
            ("Facade & Envelope", 4, 8, 3200000, 22),
            ("Interior Fit-Out", 5, 10, 4000000, 30),
            ("Landscaping & External Works", 6, 4, 800000, 38),
            ("Testing & Commissioning", 7, 4, 600000, 42),
            ("Handover & Demobilisation", 8, 2, 200000, 46),
        ]
        phase_ids = {}
        for name, idx, duration, budget, offset in phases_data:
            pid = str(uuid4())
            phase_ids[name] = pid
            db.add(WbsPhase(
                id=pid, project_id=project.id, extraction_id=extraction.id,
                name=name, order_index=idx, planned_duration_weeks=duration,
                planned_budget=budget, planned_start_offset_weeks=offset,
                status="baseline", created_at=now,
            ))

        # ══════════════════════════════════
        # MILESTONES (25)
        # ══════════════════════════════════
        milestones_data = [
            ("Site Preparation & Excavation", "month", "July 2026", 25),
            ("Site Preparation & Excavation", "month", "August 2026", 50),
            ("Site Preparation & Excavation", "month", "September 2026", 100),
            ("Foundation & Substructure", "month", "October 2026", 20),
            ("Foundation & Substructure", "month", "December 2026", 60),
            ("Foundation & Substructure", "month", "January 2027", 100),
            ("Superstructure & Core", "month", "February 2027", 15),
            ("Superstructure & Core", "month", "May 2027", 50),
            ("Superstructure & Core", "month", "August 2027", 85),
            ("Superstructure & Core", "month", "September 2027", 100),
            ("MEP Rough-In", "month", "September 2027", 10),
            ("MEP Rough-In", "month", "November 2027", 50),
            ("MEP Rough-In", "month", "January 2028", 100),
            ("Facade & Envelope", "month", "November 2027", 20),
            ("Facade & Envelope", "month", "January 2028", 60),
            ("Facade & Envelope", "month", "March 2028", 100),
            ("Interior Fit-Out", "month", "March 2028", 15),
            ("Interior Fit-Out", "month", "June 2028", 50),
            ("Interior Fit-Out", "month", "August 2028", 100),
            ("Landscaping & External Works", "month", "August 2028", 25),
            ("Landscaping & External Works", "month", "September 2028", 100),
            ("Testing & Commissioning", "month", "October 2028", 50),
            ("Testing & Commissioning", "month", "November 2028", 100),
            ("Handover & Demobilisation", "month", "November 2028", 50),
            ("Handover & Demobilisation", "month", "December 2028", 100),
        ]
        for phase_name, ptype, plabel, pct in milestones_data:
            db.add(ScheduleMilestone(
                id=str(uuid4()), project_id=project.id,
                wbs_phase_id=phase_ids[phase_name],
                title=f"{phase_name} -- {plabel}", period_type=ptype,
                period_label=plabel, expected_percent_complete=float(pct),
                status="baseline", created_at=now,
            ))

        # ══════════════════════════════════
        # BASELINE
        # ══════════════════════════════════
        db.add(Baseline(
            id=str(uuid4()), project_id=project.id,
            locked_at=now, locked_by=owner.id, created_at=now,
        ))

        # ══════════════════════════════════
        # PROGRESS REPORTS (4 reports, 2 with lag)
        # ══════════════════════════════════
        reports_data = [
            {
                "phase_name": "Site Preparation & Excavation",
                "period_label": "Week 2",
                "completed_text": "Site clearing completed. Temporary fencing installed. Water and power connections established. Access road partially paved.",
                "not_completed_text": "Access road paving not yet complete. Temporary office containers arriving next week.",
                "reason_text": "",
                "reported_percent_complete": 90.0,
            },
            {
                "phase_name": "Foundation & Substructure",
                "period_label": "Week 6",
                "completed_text": "Piling works started. 40 of 80 piles driven. Pile cap excavation for Grid A-C underway.",
                "not_completed_text": "Pile cap construction not started for Grid D-F. Excavation behind schedule due to unexpected groundwater at 3m depth.",
                "reason_text": "Groundwater encountered at 3m depth requiring dewatering. Additional equipment mobilized. Alternative supplier contacted for grade 40 concrete.",
                "reported_percent_complete": 35.0,
            },
            {
                "phase_name": "Superstructure & Core",
                "period_label": "Week 14",
                "completed_text": "Ground floor slab poured. First floor columns forming started. Rebar procurement completed.",
                "not_completed_text": "First floor slab not yet started. Formwork for columns still in progress.",
                "reason_text": "",
                "reported_percent_complete": 15.0,
            },
            {
                "phase_name": "Foundation & Substructure",
                "period_label": "Week 8",
                "completed_text": "60 of 80 piles driven. Pile cap excavation started for Grid A-C. Dewatering system operational.",
                "not_completed_text": "Pile caps for Grid D-F delayed. Concrete delivery schedule conflicts with supplier.",
                "reason_text": "Supplier delay on grade 40 concrete. Alternative supplier contacted. Dewatering reducing water table successfully.",
                "reported_percent_complete": 55.0,
            },
        ]
        report_ids = []
        for rd in reports_data:
            rid = str(uuid4())
            report_ids.append(rid)
            db.add(ProgressReport(
                id=rid, project_id=project.id,
                wbs_phase_id=phase_ids[rd["phase_name"]],
                submitted_by=contributor.id,
                period_label=rd["period_label"],
                completed_text=rd["completed_text"],
                not_completed_text=rd["not_completed_text"],
                reason_text=rd["reason_text"],
                reported_percent_complete=rd["reported_percent_complete"],
                submitted_at=now,
            ))

        # ══════════════════════════════════
        # RISK ASSESSMENTS (2 risks)
        # ══════════════════════════════════
        risk_data = [
            {
                "phase_name": "Site Preparation & Excavation",
                "expected_percent": 100.0, "reported_percent": 90.0, "variance": 10.0,
                "consistency_flag": "consistent",
                "consistency_note": "Reported work aligns with 90% completion. Access road paving is the only outstanding item.",
                "risk_level": "medium",
                "risk_reason": "10% behind expected completion due to access road paving delay.",
                "recommended_action": "Schedule paving contractor for next week to close out phase.",
                "cascading_impact": None,
            },
            {
                "phase_name": "Foundation & Substructure",
                "expected_percent": 60.0, "reported_percent": 35.0, "variance": 25.0,
                "consistency_flag": "consistent",
                "consistency_note": "Reported work (40/80 piles) is consistent with 35% completion. Gap is real and significant.",
                "risk_level": "high",
                "risk_reason": "Foundation 25% behind schedule due to unexpected groundwater requiring dewatering. Pile driving slowed by ground conditions.",
                "recommended_action": "Mobilize additional dewatering equipment. Consider night shifts for pile driving to recover schedule. Escalate to project steering committee.",
                "cascading_impact": [
                    {"phase_name": "Superstructure & Core", "phase_id": phase_ids["Superstructure & Core"],
                     "note": "Phase 'Superstructure & Core' start may be pushed back by ~20 days due to upstream delay"},
                    {"phase_name": "MEP Rough-In", "phase_id": phase_ids["MEP Rough-In"],
                     "note": "Phase 'MEP Rough-In' start may be pushed back by ~20 days due to upstream delay"},
                ],
            },
        ]
        for rd in risk_data:
            db.add(RiskAssessment(
                id=str(uuid4()), report_id=report_ids[1],
                project_id=project.id,
                wbs_phase_id=phase_ids[rd["phase_name"]],
                expected_percent=rd["expected_percent"],
                reported_percent=rd["reported_percent"],
                variance=rd["variance"],
                consistency_flag=rd["consistency_flag"],
                consistency_note=rd["consistency_note"],
                risk_level=rd["risk_level"],
                risk_reason=rd["risk_reason"],
                recommended_action=rd["recommended_action"],
                cascading_impact=rd.get("cascading_impact"),
                created_at=now,
            ))

        # ══════════════════════════════════
        # HUMAN CHAT MESSAGES (6)
        # ══════════════════════════════════
        chat_data = [
            (owner.id, "Hey Jane, have you seen the foundation report? The groundwater issue looks serious."),
            (contributor.id, "Yes, I submitted it yesterday. The dewatering equipment should arrive Monday. I've also contacted an alternative concrete supplier."),
            (owner.id, "Good. Let's schedule a site visit this week to assess the situation firsthand."),
            (contributor.id, "Wednesday morning works for me. I'll invite the structural engineer too. We should also review the pile driving schedule."),
            (owner.id, "Perfect. Also, the client is asking about the schedule impact. Can you prepare a brief update?"),
            (contributor.id, "Sure, I'll have it ready by Tuesday. Will include the revised pile driving timeline and updated foundation completion estimate."),
        ]
        for sender_id, content in chat_data:
            db.add(Message(
                id=str(uuid4()), project_id=project.id, sender_id=sender_id,
                sender_type="human", content=content, created_at=now,
            ))

        # ══════════════════════════════════
        # AI ASSISTANT CONVERSATION (3 Q&A pairs)
        # ══════════════════════════════════
        ai_conv = AiConversation(
            id=str(uuid4()), project_id=project.id, user_id=owner.id, created_at=now,
        )
        db.add(ai_conv)
        await db.flush()

        ai_qa = [
            ("user", "Is my project on schedule?"),
            ("assistant",
             "Based on the current project data, your project is NOT fully on schedule. "
             "The Foundation & Substructure phase is currently HIGH RISK with a 25% variance -- "
             "expected 60% complete but only 35% reported. "
             "The delay is caused by unexpected groundwater encountered at 3m depth, requiring dewatering. "
             "The Site Preparation phase is at MEDIUM RISK with a 10% variance due to access road paving delay. "
             "All other phases have no reported progress yet."),
            ("user", "What's my biggest risk right now?"),
            ("assistant",
             "Your biggest risk is in the Foundation & Substructure phase, classified as HIGH RISK. "
             "The phase is 25% behind schedule (expected 60%, reported 35%). "
             "This has cascading impact on downstream phases -- Superstructure & Core and MEP Rough-In "
             "may both be pushed back by approximately 20 days if the foundation delay is not recovered. "
             "Recommended action: mobilize additional dewatering equipment and consider night shifts for "
             "pile driving to recover schedule."),
            ("user", "What should I do next?"),
            ("assistant",
             "Based on the risk data, here are your priority actions:\n"
             "1) Mobilize additional dewatering equipment immediately to address the groundwater issue.\n"
             "2) Consider night shifts for pile driving to recover the 25% schedule gap.\n"
             "3) Schedule a site visit to assess the situation firsthand.\n"
             "4) Prepare a client update on the revised timeline, especially for foundation and structural phases.\n"
             "5) Contact the alternative concrete supplier to resolve the delivery schedule conflict."),
        ]
        for role, content in ai_qa:
            db.add(AiMessage(
                id=str(uuid4()), conversation_id=ai_conv.id,
                role=role, content=content, created_at=now,
            ))

        await db.commit()

    print("=" * 60)
    print("  DEMO DATABASE RESET AND SEEDED SUCCESSFULLY")
    print("=" * 60)
    print(f"  Login:      owner@demo.com / {PASSWORD}")
    print(f"  Login:      site@demo.com  / {PASSWORD}")
    print(f"  Project:    Skyline Tower Complex (Dubai, UAE)")
    print(f"  Status:     active (baseline locked)")
    print(f"  Documents:  4")
    print(f"  Phases:     9 WBS phases")
    print(f"  Milestones: 25")
    print(f"  Reports:    4 (2 Foundation with lag)")
    print(f"  Risks:      2 (1 Medium, 1 High with cascading)")
    print(f"  Chat:       6 human messages")
    print(f"  AI:         3 Q&A pairs")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(reset_and_seed())
