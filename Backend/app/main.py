from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.openapi.utils import get_openapi
from app.routers import auth, projects, documents, dashboard, reports, risk, chat, analytics

TAG_METADATA = [
    {"name": "auth", "description": "User registration, login, and JWT authentication."},
    {"name": "projects", "description": "Project CRUD, membership, document extraction, and baseline management."},
    {"name": "documents", "description": "Upload and list project documents (PDF, DOCX, XLSX)."},
    {"name": "dashboard", "description": "Computed project dashboard with phase timeline, budget, and risk summary."},
    {"name": "reports", "description": "Submit and list weekly progress reports with photo/video attachments."},
    {"name": "risk", "description": "AI-powered risk analysis that compares reported vs. expected progress."},
    {"name": "chat", "description": "Team messaging and AI assistant grounded in project data."},
]

app = FastAPI(
    title="Sitesense API",
    description=(
        "AI-powered construction project intelligence platform.\n\n"
        "Sitesense helps construction teams track project progress, identify risks early, "
        "and collaborate through an AI assistant that understands project data.\n\n"
        "## Quick Start\n"
        "1. **Register** an account with `POST /auth/register`\n"
        "2. **Login** with `POST /auth/login` to get a JWT token\n"
        "3. Click the **Authorize** button above and enter `Bearer <token>`\n"
        "4. **Create a project** with `POST /projects`\n"
        "5. **Upload documents** with `POST /projects/{id}/documents`\n"
        "6. **Extract data** with `POST /projects/{id}/documents/extract`\n"
        "7. **Lock baseline** with `POST /projects/{id}/baseline`\n"
        "8. **Submit reports** and watch the AI analyze risks automatically\n\n"
        "## Demo Credentials\n"
        "- Owner: `owner@demo.com` / `pass123`\n"
        "- Contributor: `site@demo.com` / `pass123`\n\n"
        "## Authentication\n"
        "All endpoints (except `/auth/*`, `/health`, `/`) require a JWT Bearer token. "
        "Pass it as `Authorization: Bearer <token>` in the request header."
    ),
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    openapi_tags=TAG_METADATA,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Catch-all handler -- returns clean JSON instead of HTML error pages."""
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Internal server error",
            "error": str(exc)[:200],
            "path": str(request.url),
        },
    )


@app.exception_handler(500)
async def internal_error_handler(request: Request, exc):
    return JSONResponse(
        status_code=500,
        content={"detail": "Something went wrong. Please try again."},
    )


app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(documents.router)
app.include_router(dashboard.router)
app.include_router(reports.router)
app.include_router(risk.router)
app.include_router(chat.router)
app.include_router(analytics.router)


@app.get("/health", tags=["system"])
async def health_check():
    return {"status": "ok"}


@app.get("/", tags=["system"], summary="API info", description="Returns basic API information and useful links.")
async def root():
    return {
        "name": "Sitesense API",
        "version": "0.1.0",
        "docs": "/docs",
        "redoc": "/redoc",
        "health": "/health",
    }


@app.get("/summary", tags=["system"], summary="API endpoint summary", description="Lists all available API endpoints grouped by module.")
async def api_summary():
    return {
        "auth": [
            "POST /auth/register -- Create user account",
            "POST /auth/login -- Get JWT token",
            "GET /auth/me -- Get current user info",
        ],
        "projects": [
            "POST /projects -- Create project (auto-adds owner as member)",
            "GET /projects -- List user's projects",
            "GET /projects/{id} -- Project detail (membership check)",
            "POST /projects/{id}/members -- Add contributor by email (owner only)",
            "GET /projects/{id}/members -- List project members",
        ],
        "documents": [
            "POST /projects/{id}/documents -- Upload document (owner only)",
            "GET /projects/{id}/documents -- List documents (all 4 type slots)",
        ],
        "extraction (via projects router)": [
            "POST /projects/{id}/documents/extract -- Trigger AI extraction (owner only)",
            "GET /projects/{id}/extraction -- Get draft extraction",
            "PUT /projects/{id}/extraction -- Edit extraction (owner only)",
        ],
        "baseline (via projects router)": [
            "POST /projects/{id}/baseline -- Lock baseline (owner only)",
            "GET /projects/{id}/baseline -- Get locked baseline",
        ],
        "dashboard": [
            "GET /projects/{id}/dashboard -- Computed dashboard data",
        ],
        "reports": [
            "POST /projects/{id}/reports -- Submit progress report",
            "GET /projects/{id}/reports -- List reports",
            "GET /projects/{id}/reports/{reportId} -- Report detail",
            "POST /projects/{id}/reports/{reportId}/media -- Attach media to report",
        ],
        "risk": [
            "POST /projects/{id}/reports/{reportId}/analyze -- Trigger risk analysis",
            "GET /projects/{id}/risks -- List all risk assessments",
            "GET /projects/{id}/risks/latest -- Latest risk per phase",
        ],
        "chat": [
            "POST /projects/{id}/messages -- Send human message",
            "GET /projects/{id}/messages -- Get message history",
            "POST /projects/{id}/ai-chat -- Ask AI assistant",
            "GET /projects/{id}/ai-chat/history -- Get AI conversation",
        ],
        "total_endpoints": 28,
    }


def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
        tags=TAG_METADATA,
    )
    schema["components"] = schema.get("components", {})
    schema["components"]["securitySchemes"] = {
        "Bearer Auth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
            "description": "Paste your JWT token here. Get one from POST /auth/login.",
        }
    }
    schema["security"] = [{"Bearer Auth": []}]
    app.openapi_schema = schema
    return app.openapi_schema


app.openapi = custom_openapi
