# LegalEase — AI-Powered Legal Document Intelligence & Risk Assessment Platform

LegalEase helps startups, entrepreneurs, and small businesses screen contracts by extracting page-referenced clauses, identifying potential risks with transparent Python scoring, comparing clauses against illustrative reference templates via FAISS RAG, detecting missing clause categories, and generating downloadable ReportLab PDF reports.

> **Disclaimer:** LegalEase is an AI-assisted document review tool. Its findings are informational and may be incomplete or inaccurate. It does not provide legal advice or replace review by a qualified legal professional.

---

## Architecture & Tech Stack

- **Frontend:** Streamlit (7-page SaaS UI with custom navy/white/blue CSS)
- **Backend:** Python, FastAPI, Uvicorn
- **Authentication & Security:** Argon2id password hashing, RFC 7519 HS256 JWT, HttpOnly secure cookies, CSRF-hardened headers/cookies, role-based access control (`admin`, `legal_reviewer`, `employee`), pluggable distributed sliding-window rate limiting (Redis-backed with thread-safe in-memory dev fallback), and tenant-isolated workspaces
- **Generative AI:** Google Gemini (`google-genai`, `langchain-google-genai`), Groq (`langchain-openai` OpenAI-compatible endpoint) or a local Ollama model (`langchain-ollama`), chosen with `LLM_PROVIDER`, with Pydantic structured outputs and explicit deterministic fallback when no provider is configured or calls fail
- **Agentic Orchestration:** LangGraph (`StateGraph` with parallel fan-out for Risk Assessment, RAG Comparison, and Missing Clause Detection, followed by Evidence Verification)
- **RAG & Embeddings:** FAISS + Sentence Transformers (`all-MiniLM-L6-v2` with offline deterministic fallback) + LangChain `BaseRetriever`
- **Document Processing:** PyMuPDF (`pymupdf`) for PDFs, `python-docx` for Word files
- **Persistence:** SQLite + SQLAlchemy 2.0
- **PDF Reports:** ReportLab
- **Testing:** Pytest

---

## Project Structure

- `backend/` — FastAPI server, LangGraph workflow (`graph/`), specialized agents (`agents/`), ingestion (`ingestion/`), FAISS retrieval (`retrieval/`), guardrails (`guardrails/`), scoring & PDF services (`services/`), and SQLite ORM (`database/`)
- `frontend/` — Multi-page Streamlit application (`app.py`, `pages/`, `components/`, `utils/api_client.py`)
- `data/sample_contracts/` — Demo `sample_nda.pdf` and `sample_service_agreement.pdf`
- `data/reference_templates/` — Illustrative templates (`nda/`, `service_agreement/`, `employment/`, `partnership/`)
- `storage/` — Uploaded binaries, extracted page JSON, SQLite database, and FAISS vector store
- `outputs/reports/` — Generated ReportLab PDF analysis reports
- `tests/` — Automated Pytest suite (`test_upload.py`, `test_extraction.py`, `test_risk.py`, `test_api.py`, `test_auth.py`, `test_tenant_isolation.py`, `test_background_jobs.py`, `test_verification_hardening.py`, `test_admin_bootstrap.py`)

---

## Quick Start & Setup

### 1. Install dependencies
```bash
pip install -r backend/requirements.txt
```

### 2. Configure environment variables
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```

Generate secure secrets for JWT and Administrator Bootstrap:
```bash
python -c "import secrets; print('JWT_SECRET_KEY=' + secrets.token_hex(32))"
python -c "import secrets; print('ADMIN_BOOTSTRAP_SECRET=' + secrets.token_hex(32))"
```

Configure `.env`:
```env
# auto (default) | gemini | groq | ollama
LLM_PROVIDER=gemini

GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-3.5-flash-lite

GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=qwen/qwen3.8-27b

# Local model (LLM_PROVIDER=ollama): run `ollama pull llama3.2:3b` first
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=llama3.2:3b

# Cloud providers: calls per minute, retries for rate limits, clauses per Gemini call
LLM_REQUESTS_PER_MINUTE=10
LLM_RATE_LIMIT_RETRIES=5
GEMINI_BATCH_SIZE=15

MAX_UPLOAD_SIZE_MB=30
JWT_SECRET_KEY=your_generated_jwt_secret_here
ADMIN_BOOTSTRAP_SECRET=your_generated_bootstrap_secret_here
ENVIRONMENT=development
```
**Provider Selection & Fallback:** `LLM_PROVIDER` picks the provider. `gemini`, `groq` and `ollama` use exactly that provider. `auto` (the default) uses Groq if a Groq key is set, otherwise Gemini if a Gemini key is set. If no provider is available, or a call keeps failing, LegalEase falls back to keyword screening for the affected clauses and marks those results, never labelling them as AI analysis.

**Rate limits & speed:** Calls to Gemini and Groq are spaced out (`LLM_REQUESTS_PER_MINUTE`), rate-limited calls wait as long as the provider asks, and Gemini receives `GEMINI_BATCH_SIZE` clauses per call. A 20-page contract takes about 2 to 4 minutes on Gemini. A local Ollama model on a laptop can take 30 minutes or more for the same contract, so use it for small documents only. If you still see rate-limit fallbacks, lower `LLM_REQUESTS_PER_MINUTE`.

### 3. Initialize the System Administrator
Before users can create accounts, initialize the primary system administrator:
- **Via Streamlit SaaS UI:** Navigate to `http://localhost:8501`. If no administrator has been initialized, the "🚀 System Admin Setup" tab will appear. Enter your administrator email, password, and the server's `ADMIN_BOOTSTRAP_SECRET`.
- **Via REST API:**
  ```bash
  curl -X POST http://127.0.0.1:8000/api/auth/bootstrap-admin \
    -H "Content-Type: application/json" \
    -d '{
      "email": "admin@enterprise.com",
      "password": "SecurePassword123!",
      "full_name": "Primary Administrator",
      "bootstrap_secret": "your_generated_bootstrap_secret_here",
      "tenant_id": "tenant_enterprise"
    }'
  ```
Once initialized, the bootstrap endpoint and UI are permanently disabled and return HTTP 409 Conflict for any subsequent attempts.

### 4. Run the application
```bash
python run.py
```
- FastAPI Swagger Docs: `http://127.0.0.1:8000/docs`
- Streamlit SaaS UI: `http://localhost:8501`

---

## Roles & Permissions

| Role | Permissions |
|---|---|
| **Admin** | Full system & organization access: upload, analyze, view, delete any document in tenant, rebuild reference templates, provision users, manage team active status. |
| **Legal Reviewer** | Reviewer access: upload, view, analyze documents, view team member roster, view metadata and comparisons. Can only delete their own uploaded documents. |
| **Employee** | Standard user access: upload and review their own contracts, view reports. Cannot delete others' contracts or manage users. |

### Public Registration vs. Organization Provisioning
- **Public Registration (`POST /api/auth/register`):** Creates strictly `employee` accounts in dedicated, server-assigned isolated workspaces. Client-supplied `tenant_id` parameters are intentionally not accepted or trusted; the server auto-assigns a unique tenant identifier to prevent tenant enumeration or unauthorized joining of existing organizations.
- **Admin Provisioning (`POST /api/auth/users`):** Authenticated administrators can provision team members (`employee`, `legal_reviewer`, `admin`) directly within their own organization.

### Distributed Rate Limiting & CSRF Protection
- **Sliding-Window Rate Limiting:** Sensitive endpoints (`/api/auth/login`, `/api/auth/register`, `/api/auth/bootstrap-admin`) use an atomic Redis Sorted-Set (ZSET) Lua sliding-window algorithm with 128-bit member identifiers.
  - **Production:** `REDIS_URL` is mandatory by default to ensure uniform rate limiting across multiple backend instances. To opt out for single-instance setups, set `ALLOW_INMEMORY_RATE_LIMITER_IN_PRODUCTION=true`.
  - **Development:** Thread-safe in-memory sliding window fallback is used automatically when `REDIS_URL` is omitted.
- **CSRF Protection:** State-changing requests using cookie authentication require signed double-submit CSRF tokens and validated `Origin`/`Referer` headers. Direct API clients using `Authorization: Bearer <token>` bypass browser CSRF checks automatically.

### Docker
```bash
cp .env.example .env     # then fill in your keys and secrets
docker compose up --build
```
- Frontend: `http://localhost:8501`, API docs: `http://localhost:8000/docs`.
- `.env` is read at run time and is never copied into the images.
- The frontend waits until the backend `/health` check passes.
- To use a local Ollama model from Docker, set `LLM_PROVIDER=ollama`. The compose file points `OLLAMA_BASE_URL` at `host.docker.internal`, and Ollama must be running on your PC.

### Automated CI / CD
The repository includes a GitHub Actions workflow (`.github/workflows/ci.yml`) providing automated test runs with a live Redis Alpine service container on every push and pull request.

---

## FastAPI Endpoints

### Authentication & User Management
- `GET /api/auth/bootstrap-status` — Public check whether system administrator setup is completed
- `POST /api/auth/bootstrap-admin` — One-time administrator provisioning via `ADMIN_BOOTSTRAP_SECRET`
- `POST /api/auth/register` — Public self-registration (strictly creates `employee` accounts in private tenant)
- `POST /api/auth/login` — Authenticate and receive RFC 7519 HS256 JWT access token, HttpOnly cookie, and signed CSRF token
- `GET /api/auth/csrf-token` — Retrieve a fresh signed CSRF token for cookie-authenticated browser sessions
- `POST /api/auth/logout` — Clear session cookies securely (authenticated with CSRF protection)
- `GET /api/auth/me` — Authenticated user profile and organization context
- `POST /api/auth/users` — Admin provisions new team member in their tenant
- `GET /api/auth/users` — Admin and Legal Reviewer list organization team members
- `PATCH /api/auth/users/{user_id}` — Admin updates team member status with last-admin protection

### Documents & Analysis
- `GET /health` — Server, LLM provider configuration/connectivity, and upload limit status
- `POST /api/upload` — Validate, store, and extract page-referenced text from PDF/DOCX (tenant-isolated)
- `GET /api/documents` — List uploaded contracts for the authenticated tenant/user
- `GET /api/documents/{document_id}` — Document metadata and extracted pages
- `POST /api/analyze/{document_id}` — Run full LangGraph analysis pipeline (atomic CAS background task, non-blocking HTTP 202)
- `GET /api/status/{document_id}` — Real-time pipeline processing status and percent completion
- `GET /api/analysis/{document_id}` — Retrieve risk overview, findings, summary, metadata, and missing clauses
- `GET /api/metadata/{document_id}` — Retrieve 16 structured contract metadata fields with verified evidence citations
- `GET /api/clauses/{document_id}` — Retrieve segmented and classified clauses
- `GET /api/compare/{document_id}` — Side-by-side RAG comparisons against illustrative templates
- `POST /api/templates/rebuild` — Rebuild FAISS reference template vector store (Admin privilege required)
- `GET /api/reports` & `GET /api/report/{document_id}` — List and download PDF reports
- `DELETE /api/documents/{document_id}` — Delete document, extracted text, DB rows, and PDF report

---

## Running Tests

Execute the comprehensive automated test suite (including authentication, tenant isolation, atomic background jobs, evidence verification, and document workflows):

```bash
python -m pytest tests/ -v
```
