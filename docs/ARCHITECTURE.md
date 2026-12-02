# LegalEase Architecture

LegalEase is a multi-tenant AI contract intelligence platform built with **FastAPI**, **LangGraph**, **SQLAlchemy**, **FAISS / SentenceTransformers**, and **Streamlit**.

## High-Level Flow

```mermaid
flowchart TD
    UI["Streamlit Frontend (frontend/)"] -->|REST + HttpOnly JWT + CSRF| API["FastAPI Backend (backend/main.py)"]
    API --> Guard["Document & Prompt Guardrails (backend/guardrails/)"]
    Guard --> Ingest["PDF/DOCX Loader + Clause Splitter (backend/ingestion/)"]
    Ingest --> Graph["LangGraph Workflow (backend/graph/workflow.py)"]

    Graph --> Cls["Clause Classification Agent"]
    Cls --> FanOut{"Parallel Analysis Branches"}
    FanOut --> Risk["Risk Assessment Agent + Python Scoring"]
    FanOut --> RAG["RAG Template Comparison (FAISS + SentenceTransformers)"]
    FanOut --> Missing["Missing Clause Checklist Audit"]
    FanOut --> Meta["16-Field Metadata Extraction Agent"]

    Risk --> Merge["merge_results_node"]
    RAG --> Merge
    Missing --> Merge
    Meta --> Merge

    Merge --> Verify["Evidence Verification (SummaryAgent.verify_evidence)"]
    Verify --> Summary["Executive Summary + ReportLab PDF Export"]
    Summary --> DB["SQLite / PostgreSQL + Vector Store"]
```

## Key Design Principles

1. **Deterministic Transparency:** When no LLM key is configured or an API error occurs, agents fall back to deterministic heuristics and label every finding and report as `deterministic_fallback` or `hybrid_fallback`.
2. **Thread-Safe Stage Tracking:** `record_stage_progress` in `backend/graph/nodes.py` serializes parallel branch updates with a `threading.Lock()` so concurrent LangGraph nodes never overwrite `completed_stages_json`.
3. **Python-Owned Risk Scoring:** LLMs supply factor ratings (`severity`, `unfavorable_wording`, `missing_protections`, `ambiguity`), while `backend/services/scoring_service.py` computes the final weighted numerical score deterministically.
