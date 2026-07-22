"""
Run: python seed.py
Creates demo users, project, and extraction data for hackathon demo.
Idempotent: safe to run multiple times.
"""
import asyncio
from uuid import uuid4
from datetime import datetime, timezone, date, timedelta
from app.database import async_session
from app.models.user import User
from app.models.project import Project
from app.models.project_member import ProjectMember
from app.models.project_extraction import ProjectExtraction
from app.models.wbs_phase import WbsPhase
from app.models.schedule_milestone import ScheduleMilestone
from app.models.document import Document
from app.models.baseline import Baseline
from app.models.progress_report import ProgressReport
from app.models.report_media import ReportMedia
from app.models.risk_assessment import RiskAssessment
from app.models.message import Message
from app.models.ai_conversation import AiConversation
from app.models.ai_message import AiMessage
from app.services.auth import hash_password


async def seed():
    async with async_session() as db:
        from sqlalchemy import select

        result = await db.execute(select(User).where(User.email == "owner@demo.com"))
        if result.scalar_one_or_none() is not None:
            print("Database already seeded. Skipping.")
            return

        now = datetime.now(timezone.utc)
        project_start = date(2026, 7, 1)

        # --- Users ---
        owner = User(
            id=str(uuid4()),
            name="John Owner",
            email="owner@demo.com",
            password_hash=hash_password("pass123"),
            role="owner",
            created_at=now,
        )
        db.add(owner)

        contributor = User(
            id=str(uuid4()),
            name="Jane Contributor",
            email="site@demo.com",
            password_hash=hash_password("pass123"),
            role="contributor",
            created_at=now,
        )
        db.add(contributor)

        # --- Project ---
        project = Project(
            id=str(uuid4()),
            owner_id=owner.id,
            name="Skyline Tower Complex",
            location="Dubai, UAE",
            budget=25000000.00,
            duration_months=18,
            status="active",
            created_at=now,
        )
        db.add(project)

        # --- Members ---
        db.add(ProjectMember(id=str(uuid4()), project_id=project.id, user_id=owner.id, role="owner", created_at=now))
        db.add(ProjectMember(id=str(uuid4()), project_id=project.id, user_id=contributor.id, role="contributor", created_at=now))

        # --- Documents (fake uploaded) ---
        doc_types = ["contract", "schedule", "boq", "budget"]
        for dt in doc_types:
            db.add(Document(
                id=str(uuid4()),
                project_id=project.id,
                type=dt,
                file_url=f"uploads/{project.id}/{dt}.pdf",
                file_name=f"{dt}.pdf",
                file_size=123456,
                uploaded_by=owner.id,
                extraction_status="done",
                created_at=now,
            ))

        # --- Extraction ---
        extraction = ProjectExtraction(
            id=str(uuid4()),
            project_id=project.id,
            raw_ai_output={},
            extracted_project_info={
                "contractor_name": "Skyline Construction LLC",
                "start_date": project_start.isoformat(),
                "end_date": (project_start + timedelta(weeks=78)).isoformat(),
                "total_budget": 25000000,
                "notes": "Main contract for Skyline Tower Complex, 42-storey mixed-use development.",
            },
            extraction_model="gpt-4o",
            status="draft",
            created_at=now,
            updated_at=now,
        )
        db.add(extraction)
        await db.flush()

        # --- WBS Phases ---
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
        for name, order, duration, budget, offset in phases_data:
            pid = str(uuid4())
            phase_ids[name] = pid
            db.add(WbsPhase(
                id=pid,
                project_id=project.id,
                extraction_id=extraction.id,
                name=name,
                order_index=order,
                planned_duration_weeks=duration,
                planned_budget=float(budget),
                planned_start_offset_weeks=offset,
                status="baseline",
                created_at=now,
            ))

        # --- Schedule Milestones ---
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
                id=str(uuid4()),
                project_id=project.id,
                wbs_phase_id=phase_ids[phase_name],
                title=f"{phase_name} — {plabel}",
                period_type=ptype,
                period_label=plabel,
                expected_percent_complete=float(pct),
                status="baseline",
                created_at=now,
            ))

        # --- Baseline ---
        db.add(Baseline(
            id=str(uuid4()),
            project_id=project.id,
            locked_at=now,
            locked_by=owner.id,
            created_at=now,
        ))

        # --- Progress Reports (demo data for Phase 4/5) ---
        reports_data = [
            # On-track report — Site Prep
            {
                "phase_name": "Site Preparation & Excavation",
                "period_label": "Week 2",
                "completed_text": "Site clearing completed. Temporary fencing installed. Water and power connections established.",
                "not_completed_text": "Access road not yet paved.",
                "reason_text": "",
                "reported_percent_complete": 90.0,
            },
            # Lagging report — Foundation (this one should trigger risk in Phase 5)
            {
                "phase_name": "Foundation & Substructure",
                "period_label": "Week 6",
                "completed_text": "Piling works started. 40 of 80 piles driven.",
                "not_completed_text": "Pile cap construction not started. Excavation behind schedule due to unexpected groundwater.",
                "reason_text": "Groundwater encountered at 3m depth, dewatering required. Additional equipment mobilized.",
                "reported_percent_complete": 35.0,
            },
            # On-track report — Structural
            {
                "phase_name": "Superstructure & Core",
                "period_label": "Week 14",
                "completed_text": "Ground floor slab poured. First floor columns forming started.",
                "not_completed_text": "First floor slab not yet started.",
                "reason_text": "",
                "reported_percent_complete": 15.0,
            },
            # Another lagging report for demo
            {
                "phase_name": "Foundation & Substructure",
                "period_label": "Week 8",
                "completed_text": "60 of 80 piles driven. Pile cap excavation started for Grid A-C.",
                "not_completed_text": "Pile caps for Grid D-F delayed. Concrete delivery schedule conflicts.",
                "reason_text": "Supplier delay on grade 40 concrete. Alternative supplier contacted.",
                "reported_percent_complete": 55.0,
            },
        ]

        for rd in reports_data:
            phase_id = phase_ids.get(rd["phase_name"])
            if phase_id:
                db.add(ProgressReport(
                    id=str(uuid4()),
                    project_id=project.id,
                    wbs_phase_id=phase_id,
                    submitted_by=contributor.id,
                    period_label=rd["period_label"],
                    completed_text=rd["completed_text"],
                    not_completed_text=rd["not_completed_text"],
                    reason_text=rd["reason_text"],
                    reported_percent_complete=rd["reported_percent_complete"],
                    submitted_at=now,
                ))

        # --- Risk Assessments (demo data for Phase 5) ---
        risk_data = [
            {
                "phase_name": "Site Preparation & Excavation",
                "expected_percent": 100.0,
                "reported_percent": 90.0,
                "variance": 10.0,
                "consistency_flag": "consistent",
                "consistency_note": "Reported work aligns with 90% completion. Minor items outstanding.",
                "risk_level": "medium",
                "risk_reason": "10% behind expected completion. Access road paving delayed.",
                "recommended_action": "Schedule paving contractor for next week to close out phase.",
                "cascading_impact": None,
            },
            {
                "phase_name": "Foundation & Substructure",
                "expected_percent": 60.0,
                "reported_percent": 35.0,
                "variance": 25.0,
                "consistency_flag": "consistent",
                "consistency_note": "Reported work (40/80 piles) is consistent with 35% completion. Gap is real.",
                "risk_level": "high",
                "risk_reason": "Foundation 25% behind schedule due to unexpected groundwater. Dewatering required.",
                "recommended_action": "Mobilize additional dewatering equipment. Consider night shifts for pile driving to recover schedule.",
                "cascading_impact": [
                    {"phase_name": "Superstructure & Core", "note": "Phase 'Superstructure & Core' start may be pushed back by ~20 days due to upstream delay"},
                    {"phase_name": "MEP Rough-In", "note": "Phase 'MEP Rough-In' start may be pushed back by ~20 days due to upstream delay"},
                ],
            },
        ]

        for rd in risk_data:
            phase_id = phase_ids.get(rd["phase_name"])
            if phase_id:
                cascading = rd.get("cascading_impact")
                if cascading:
                    for c in cascading:
                        for pname, pid in phase_ids.items():
                            if pname == c["phase_name"]:
                                c["phase_id"] = pid
                                break

                db.add(RiskAssessment(
                    id=str(uuid4()),
                    report_id=str(uuid4()),
                    project_id=project.id,
                    wbs_phase_id=phase_id,
                    expected_percent=rd["expected_percent"],
                    reported_percent=rd["reported_percent"],
                    variance=rd["variance"],
                    consistency_flag=rd["consistency_flag"],
                    consistency_note=rd["consistency_note"],
                    risk_level=rd["risk_level"],
                    risk_reason=rd["risk_reason"],
                    recommended_action=rd["recommended_action"],
                    cascading_impact=cascading,
                    created_at=now,
                ))

        # ── Human Chat Messages (demo data) ──
        chat_messages = [
            (owner.id, "Hey Jane, have you seen the foundation report? Groundwater issue looks serious."),
            (contributor.id, "Yes, I submitted it yesterday. The dewatering equipment should arrive Monday."),
            (owner.id, "Good. Let's schedule a site visit this week to assess the situation firsthand."),
            (contributor.id, "I'll set it up. Wednesday morning works for me. I'll invite the structural engineer too."),
            (owner.id, "Perfect. Also, the client is asking about the schedule impact. Can you prepare a brief update?"),
            (contributor.id, "Sure, I'll have it ready by Tuesday. Will include the revised pile driving timeline."),
        ]
        for sender_id, content in chat_messages:
            db.add(Message(
                id=str(uuid4()),
                project_id=project.id,
                sender_id=sender_id,
                sender_type="human",
                content=content,
                created_at=now,
            ))

        # ── AI Conversation (demo data) ──
        ai_conv = AiConversation(
            id=str(uuid4()),
            project_id=project.id,
            user_id=owner.id,
            created_at=now,
        )
        db.add(ai_conv)
        await db.flush()

        ai_messages_data = [
            ("user", "Is my project on schedule?"),
            ("assistant", "Based on the current project data, your project is NOT fully on schedule. The Foundation Works phase is currently HIGH RISK with a 25% variance — expected 60% complete but only 35% reported. The delay is caused by unexpected groundwater encountered at 3m depth, requiring dewatering. The Site Preparation phase is at MEDIUM RISK with a 10% variance. All other phases have no reported progress yet."),
            ("user", "What's my biggest risk right now?"),
            ("assistant", "Your biggest risk is in the Foundation Works phase, which is classified as HIGH RISK. The phase is 25% behind schedule (expected 60%, reported 35%). This has cascading impact on downstream phases — Structural Frame and MEP Rough-In may both be pushed back by approximately 20 days if the foundation delay is not recovered. Recommended action: mobilize additional dewatering equipment and consider night shifts for pile driving to recover schedule."),
            ("user", "What should I do next?"),
            ("assistant", "Based on the risk data, here are your priority actions: 1) Mobilize additional dewatering equipment immediately to address the groundwater issue. 2) Consider night shifts for pile driving to recover the 25% schedule gap. 3) Schedule a site visit to assess the situation firsthand. 4) Prepare a client update on the revised timeline, especially for the foundation and structural phases. 5) Contact the alternative concrete supplier to resolve the delivery schedule conflict."),
        ]
        for role, content in ai_messages_data:
            db.add(AiMessage(
                id=str(uuid4()),
                conversation_id=ai_conv.id,
                role=role,
                content=content,
                created_at=now,
            ))

        await db.commit()
        print("Seeded successfully:")
        print(f"  Owner:       owner@demo.com / pass123 (id={owner.id})")
        print(f"  Contributor: site@demo.com  / pass123 (id={contributor.id})")
        print(f"  Project:     Skyline Tower Complex (id={project.id})")
        print(f"  Phases:      {len(phases_data)}")
        print(f"  Milestones:  {len(milestones_data)}")
        print(f"  Documents:   {len(doc_types)}")
        print(f"  Reports:     {len(reports_data)} demo progress reports (2 for Foundation with lag)")
        print(f"  Risks:       2 risk assessments (1 Medium, 1 High with cascading)")
        print(f"  Chat:        6 human messages + AI conversation (3 Q&A pairs)")
        print(f"  Baseline:    locked")


if __name__ == "__main__":
    asyncio.run(seed())
