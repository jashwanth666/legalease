"""Regression tests for report-accuracy bugs found on a real Software Development Agreement."""

from backend.agents.risk_agent import RiskAgent
from backend.agents.summary_agent import SummaryAgent
from backend.schemas.clause import ExtractedClause


def _assess(text: str, category: str = "Other"):
    clause = ExtractedClause(
        clause_id="CL-001", title="Test", category=category, original_text=text, page_number=1
    )
    return RiskAgent._assess_deterministic(clause, None, source="deterministic_fallback")


def test_headings_for_convenience_is_not_a_termination_risk():
    finding = _assess(
        '"Deliverables" means the source code. Headings are for convenience only.', "Definitions"
    )
    assert finding.finding_type != "detected_risk"
    assert "termination" not in finding.risk_title.lower()


def test_termination_without_refund_is_detected():
    finding = _assess(
        "Provider may terminate this Agreement for convenience at any time without refund of prepaid fees.",
        "Termination",
    )
    assert finding.finding_type == "detected_risk"
    assert finding.risk_title == "Unbalanced termination without refund"


def test_plain_termination_for_convenience_is_flagged_for_review_not_scored():
    finding = _assess(
        "Client may terminate for convenience on thirty days' notice and shall pay for accepted work.",
        "Termination",
    )
    assert finding.finding_type == "uncertain_finding"
    assert finding.risk_score is None


def test_combined_sections_are_not_reported_missing():
    classified = [
        {"clause_id": "CL-1", "category": "Confidentiality", "uncertain": False},
        {"clause_id": "CL-2", "category": "Liability", "uncertain": False},
        {"clause_id": "CL-3", "category": "Dispute Resolution", "uncertain": False},
    ]
    clauses = [
        {"clause_id": "CL-1", "section_title": "6. CONFIDENTIALITY AND DATA",
         "original_text": "Developer shall process personal data only on documented instructions."},
        {"clause_id": "CL-2", "section_title": "8. LIABILITY AND INDEMNITY",
         "original_text": "Developer shall defend and indemnify Client against third-party IP claims."},
        {"clause_id": "CL-3", "section_title": "10. GOVERNING LAW AND DISPUTES",
         "original_text": "This Agreement is governed by the laws of India."},
    ]
    result = SummaryAgent.detect_missing_clauses("Service Agreement", classified, clauses=clauses)
    missing = {m["category"] for m in result["missing_categories"]}
    assert {"Data Protection", "Indemnification", "Jurisdiction"}.isdisjoint(missing)
    assert "Force Majeure" in missing
    assert result["detected_by_clause_text"]["Indemnification"] == ["CL-2"]

    # Without clause text the old behaviour (category-only) is unchanged
    legacy = SummaryAgent.detect_missing_clauses("Service Agreement", classified)
    assert "Data Protection" in {m["category"] for m in legacy["missing_categories"]}


def test_vector_store_rebuilds_when_only_unusable_index_file_exists(tmp_path, monkeypatch):
    import backend.retrieval.vectorstore as vs
    from backend.retrieval.embeddings import EmbeddingService

    templates = tmp_path / "templates"
    (templates / "service").mkdir(parents=True)
    (templates / "service" / "service_reference.txt").write_text(
        "1. Liability\n\nEach party's aggregate liability is capped at fees paid in the preceding twelve months.",
        encoding="utf-8",
    )
    store = vs.ReferenceVectorStore(tmp_path / "vs", templates, EmbeddingService(allow_download=False))
    assert store.build_index() == 1
    # Simulate the broken on-disk state: metadata + FAISS file, no numpy vectors, FAISS disabled
    store.vectors_path.unlink()
    store.index_path.write_bytes(b"stale")
    monkeypatch.setattr(vs, "_FAISS_AVAILABLE", False)
    vs._LOADED_META_CACHE.clear()

    fresh = vs.ReferenceVectorStore(tmp_path / "vs", templates, EmbeddingService(allow_download=False))
    results = fresh.search("aggregate liability capped at fees paid", top_k=1, min_similarity=0.0)
    assert results and results[0]["similarity_score"] > 0.0
    assert fresh.vectors_path.exists()


def test_pdf_summary_markdown_is_rendered_not_printed():
    from reportlab.platypus import Paragraph
    from backend.services.pdf_service import _markdown_to_flowables
    from reportlab.lib.styles import getSampleStyleSheet

    styles = getSampleStyleSheet()
    md = "# Executive Summary\n\n## 1. Overview\nPlain **bold** text.\n\n* CL-007: *Medium* risk\n  * nested\n1. First question\n*\n"
    flowables = _markdown_to_flowables(md, styles["BodyText"], styles["Heading3"])
    texts = [f.text for f in flowables if isinstance(f, Paragraph)]
    assert texts[0] == "Executive Summary" and texts[1] == "1. Overview"
    assert "<b>bold</b>" in texts[2]
    assert any("<i>Medium</i>" in t for t in texts)
    assert not any(t.lstrip().startswith(("#", "*")) for t in texts)


def test_skipped_comparisons_do_not_mark_an_ai_run_as_fallback():
    from backend.graph.nodes import merge_results_node

    state = {
        "classified_clauses": [{"classification_source": "gemini"}],
        "risk_results": [{"analysis_source": "gemini"}],
        "comparison_results": [
            {"analysis_source": "gemini"},
            {"analysis_source": "deterministic_fallback", "insufficient_evidence": True},
        ],
        "llm_telemetry": [{"gemini_status": "ok", "fallback_used": False}],
    }
    merged = merge_results_node(state)
    assert merged["analysis_mode"] == "gemini"
    assert merged["gemini_status"] == "ok"
    assert merged["fallback_used"] is False


def test_page_citations_are_removed_only_for_word_documents():
    from backend.agents.summary_agent import _strip_invented_pages

    text = "Cap (CL-011 | DOCX Para 41, Page 8): see notes (page 3)."
    assert _strip_invented_pages(text, [{"location_type": "docx_paragraph"}]) == "Cap (CL-011 | DOCX Para 41): see notes."
    assert _strip_invented_pages(text, [{"location_type": "pdf_page"}]) == text
