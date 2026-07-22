# Frontend Plan — Index

This folder contains the complete phased implementation plan for the Sitesense frontend.

## Plan Files

| File | Content |
|------|---------|
| `00-FRONTEND-PHASES-OVERVIEW.md` | 10 phases with descriptions, endpoints consumed, field mapping, deliverables |
| `01-PHASE-1-FOUNDATION.md` | Foundation layer — types, API client, auth context, React Query hooks, store cleanup |
| `02-PHASE-2-AUTH.md` | Auth flow — login, register, auth provider, header updates |
| `03-PHASE-3-PROJECTS.md` | Project management — list, detail, create dialog, members dialog |
| `04-PHASE-4-DOCUMENTS.md` | Documents & AI extraction — upload, extraction preview, baseline lock, Gantt update |
| `05-PHASE-5-DASHBOARD.md` | Dashboard — health score, timeline, budget, phase breakdown, risk summary |
| `06-PHASE-6-REPORTS.md` | Progress reports — submit form, report list, media attachments |
| `07-PHASE-7-RISKS.md` | Risk assessments — list, filter, sort, drill-down |
| `08-PHASE-8-CHAT.md` | Team chat — messages, send, role badges, auto-scroll |
| `09-PHASE-9-ASSISTANT.md` | AI assistant — context-aware Q&A, conversation history, suggestions |
| `10-PHASE-10-POLISH.md` | Polish — error boundary, skeletons, responsive, performance, demo checklist |

## Phases Summary

| Phase | Name | Key Endpoints | Complexity | Status |
|-------|------|---------------|------------|--------|
| **P1** | Foundation Layer | — | High (sets up everything) | ✅ Written |
| **P2** | Authentication Flow | `/auth/*` | Low | ✅ Written |
| **P3** | Project Management | `/projects`, `/members` | Medium | ✅ Written |
| **P4** | Documents & AI Extraction | `/documents`, `/extraction`, `/baseline` | High | ✅ Written |
| **P5** | Project Dashboard | `/dashboard`, `/risks/latest` | Medium | ✅ Written |
| **P6** | Progress Reports | `/reports`, `/media` | Medium | ✅ Written |
| **P7** | AI Risk Analysis | `/risks` | Low | ✅ Written |
| **P8** | Team Chat | `/messages` | Low | ✅ Written |
| **P9** | AI Assistant | `/ai-chat` | Medium | ✅ Written |
| **P10** | Polish & Demo Readiness | — | Medium | ✅ Written |

## Implementation Order

1. Start with `01-PHASE-1-FOUNDATION.md` — everything depends on it
2. Then `02-PHASE-2-AUTH.md` — needed for authenticated routes
3. Then `03-PHASE-3-PROJECTS.md` — project list + detail page
4. Then `04-PHASE-4-DOCUMENTS.md` — extraction + baseline (unlocks dashboard)
5. Then `05-PHASE-5-DASHBOARD.md` — reads from baseline/extraction
6. Then `06-PHASE-6-REPORTS.md` — needs baseline
7. Then `07-PHASE-7-RISKS.md` — needs reports
8. Then `08-PHASE-8-CHAT.md` — independent but better after reports
9. Then `09-PHASE-9-ASSISTANT.md` — independent but better after data exists
10. Finally `10-PHASE-10-POLISH.md` — after everything works
