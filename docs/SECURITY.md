# Security Posture

LegalEase enforces layered security controls across authentication, multi-tenancy, file ingestion, and rate limiting:

- **Password Hashing:** Argon2id (`backend/auth/security.py`) with constant-time verification.
- **Session Tokens & CSRF:** HS256 JWT (24 h expiry). The Streamlit UI keeps the token in server-side `st.session_state` and sends it as a `Bearer` header. The API also sets an `HttpOnly` cookie for other browser clients; cookie-authenticated mutating requests require a signed double-submit CSRF token plus an Origin/Referer check (`backend/auth/deps.py`).
- **Token Revocation:** Each user has a `token_version` embedded in the JWT (`tv` claim). Logout and password change bump it, invalidating every previously issued token for that user on all devices (`backend/api/auth.py`).
- **Production Startup Validation:** `Settings.validate_production_security()` in `backend/config.py` refuses startup if `ENVIRONMENT=production` with weak/default `JWT_SECRET_KEY`, missing `ADMIN_BOOTSTRAP_SECRET`, wildcard CORS `*`, or missing `REDIS_URL` (unless explicitly opted out).
- **Multi-Tenant Isolation:** Every document, clause, comparison, and report is scoped to `tenant_id` in the database (`backend/api/access.py`); employees additionally see only their own documents. On disk, uploads live in per-tenant folders under `storage/uploads/`, but extracted text (`storage/extracted/`) and PDF reports (`outputs/reports/`) share flat folders, so isolation there relies on the database checks. `resolve_contained_path` prevents path traversal. Files are stored unencrypted.
- **Upload & Prompt Guardrails:** Streaming upload size checks (30 MB default), magic-byte validation, encrypted PDF/zip-bomb rejection, and `<untrusted_contract_text>` prompt fencing.
- **Rate Limiting:** Redis-backed sliding-window rate limiter (`backend/services/rate_limiter.py`) with in-memory fallback for local development. Auth endpoints are limited per client IP (`X-Forwarded-For` is honoured only when `TRUST_PROXY_HEADERS=true`); upload and analysis are limited per user.
