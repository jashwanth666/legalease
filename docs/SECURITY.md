# Security Posture

LegalEase enforces layered security controls across authentication, multi-tenancy, file ingestion, and rate limiting:

- **Password Hashing:** Argon2id (`backend/auth/security.py`) with constant-time verification.
- **Session Tokens & CSRF:** HS256 JWT stored in `HttpOnly` cookies with signed CSRF protection (`backend/api/auth.py`).
- **Production Startup Validation:** `Settings.validate_production_security()` in `backend/config.py` refuses startup if `ENVIRONMENT=production` with weak/default `JWT_SECRET_KEY`, missing `ADMIN_BOOTSTRAP_SECRET`, wildcard CORS `*`, or missing `REDIS_URL` (unless explicitly opted out).
- **Multi-Tenant Isolation:** Every document, clause, comparison, and report is scoped to `tenant_id` at both the database and filesystem (`resolve_contained_path`) layers.
- **Upload & Prompt Guardrails:** Streaming upload size checks (30 MB default), magic-byte validation, encrypted PDF/zip-bomb rejection, and `<untrusted_contract_text>` prompt fencing.
- **Rate Limiting:** Redis-backed sliding-window rate limiter (`backend/services/rate_limiter.py`) with in-memory fallback for local development.
