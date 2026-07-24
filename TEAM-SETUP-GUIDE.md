# Team Setup Guide — Pre-Hackathon Checklist

> Every team member MUST complete this before arriving. No internet during hackathon.

---

## Everyone (All 5 Members)

### Required Software

| Tool | Version | Download | Why |
|------|---------|----------|-----|
| **Git** | Latest | https://git-scm.com/download | Version control |
| **Node.js** | v20+ | https://nodejs.org | Frontend runtime |
| **Python** | 3.11+ | https://python.org/downloads | Backend runtime |
| **VS Code** or **Cursor** | Latest | https://cursor.sh | Code editor (Cursor for AI hackathon) |
| **GitHub Account** | — | https://github.com | Repo access |

### Clone the Repo
```bash
git clone https://github.com/Yobil-Job/mywebapplication.git
cd mywebapplication
```

### Verify Installation
```bash
python --version      # Should show 3.11+
node --version        # Should show v20+
git --version         # Any recent version
```

---

## Backend Devs (2 people)

### Install Python Packages
```bash
cd Backend
pip install fastapi uvicorn sqlalchemy alembic pydantic pydantic-settings python-jose passlib python-multipart python-dotenv httpx pytest pytest-asyncio PyPDF2 python-docx openpyxl aiosqlite
```

### Verify Backend Runs
```bash
cd Backend
python -m uvicorn app.main:app --port 8000 --reload
# Open http://localhost:8000/docs — should show Swagger UI
```

### Create .env File
Create `Backend/.env` with these exact values:
```env
DATABASE_URL=sqlite+aiosqlite:///./sitesense.db
JWT_SECRET=sitesense-hackathon-secret-key-2026
JWT_ALGORITHM=HS256
JWT_EXPIRY_HOURS=24
OPENAI_API_KEY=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
OPENAI_API_BASE=https://models.inference.ai.azure.com
OPENAI_MODEL=gpt-4o
CLOUDINARY_CLOUD_NAME=drpxtiiab
CLOUDINARY_API_KEY=622557453575774
CLOUDINARY_API_SECRET=-rtTSwO4WArfH1unLruiiLUMmVc
```

### Quick Test
```bash
cd Backend
python -c "from app.main import app; print('Backend imports OK')"
```

---

## Frontend Dev (1 person)

### Install Node Packages
```bash
cd Frontend/plan-whisperer-65-main
npm install
```

### Verify Frontend Runs
```bash
npm run dev
# Open http://localhost:5173 — should show landing page
```

### Create .env (if needed)
Frontend uses proxy to backend — no `.env` needed. Just ensure backend runs on port 8000.

### Quick Test
```bash
cd Frontend/plan-whisperer-65-main
npm run build
# Should complete without errors
```

---

## AI Expert (1 person)

### Same as Backend Dev PLUS:
```bash
pip install openai httpx
```

### Test AI Access
```bash
python -c "
import httpx
r = httpx.post('https://models.inference.ai.azure.com/chat/completions',
    headers={'Authorization': 'Bearer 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'},
    json={'model': 'gpt-4o', 'messages': [{'role': 'user', 'content': 'Say hello'}], 'max_tokens': 10})
print(r.json()['choices'][0]['message']['content'])
"
```

### Know These Files
| File | What It Does |
|------|-------------|
| `Backend/app/ai/client.py` | OpenAI API calls |
| `Backend/app/ai/prompts.py` | Extraction prompt |
| `Backend/app/ai/risk_prompts.py` | Risk analysis prompt |
| `Backend/app/services/risk.py` | Risk + vision analysis |

---

## UI/UX Designer (1 person)

### Same as Frontend Dev PLUS:
- Figma or design tool of choice (for mockups if needed)
- Browser DevTools knowledge

### Know These Files
| File | What It Does |
|------|-------------|
| `Frontend/.../src/styles.css` | Theme colors (oklch format) |
| `Frontend/.../src/components/ui/*.tsx` | shadcn/ui components |
| `Frontend/.../src/routes/index.tsx` | Landing page |
| `Frontend/.../src/routes/__root.tsx` | App layout |

---

## Pre-Hackathon Checklist

```
□ Git installed and configured (git config user.name, user.email)
□ Python 3.11+ installed
□ Node.js 20+ installed
□ Cursor or VS Code installed
□ Repo cloned
□ Backend runs (port 8000, Swagger at /docs)
□ Frontend runs (port 5173)
□ .env file created in Backend/
□ AI access tested (GitHub Models PAT works)
□ All pip packages installed (no internet during hackathon!)
□ All npm packages installed (no internet during hackathon!)
```

---

## During Hackathon — No Internet Rule

**CRITICAL:** Assume no internet access during the 20 hours. Everything must be pre-installed.

If someone misses a package:
- Python: `pip install --no-deps <package>` won't work without internet
- Node: `npm install` won't work without internet
- **Solution:** One person hotspot phone for emergency installs ONLY

---

## Quick Reference Commands

```bash
# Start backend
cd Backend && python -m uvicorn app.main:app --port 8000 --reload

# Start frontend
cd Frontend/plan-whisperer-65-main && npm run dev

# Run tests
cd Backend && python -m pytest

# OpenAPI docs
http://localhost:8000/docs

# Reset demo
cd Backend && python seed_demo.py
```
