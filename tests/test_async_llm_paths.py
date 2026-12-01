"""Regression tests for async live-LLM paths in comparison, risk, and metadata agents."""

import asyncio
from unittest.mock import AsyncMock, MagicMock

from backend.agents.comparison_agent import (
    ComparisonAgent,
    GeminiBatchComparison,
    GeminiSingleComparison,
)
from backend.agents.metadata_agent import MetadataAgent
from backend.agents.risk_agent import RiskAgent
from backend.schemas.clause import ClauseClassification, ExtractedClause
from backend.schemas.risk import (
    GeminiBatchRiskAssessment,
    GeminiSingleRiskAssessment,
    RiskFactorInputs,
)
from backend.services.llm_service import LLMInvocationError


def _sample_clause() -> ExtractedClause:
    return ExtractedClause(
        clause_id="C1",
        title="Limitation of Liability",
        category="Liability",
        original_text="Total liability under this Agreement shall not exceed fees paid in the prior 12 months.",
        page_number=2,
        location_type="pdf_page",
        section_title="Section 5",
    )


def test_acompare_clauses_returns_gemini_mode_and_no_fallback():
    llm_service = MagicMock()
    llm_service.is_available = True
    llm_service.ainvoke_structured = AsyncMock(
        return_value=GeminiBatchComparison(
            comparisons=[
                GeminiSingleComparison(
                    clause_id="C1",
                    differences=["Mutual cap of 12 months fees."],
                    potential_implications="Limits recovery for direct damages.",
                    recommendation="Consider carve-outs for IP infringement and confidentiality.",
                )
            ]
        )
    )
    retriever = MagicMock()
    retriever.store.embedding_service.backend_name = "sentence_transformers"
    retriever.store.embedding_service.embedding_label = "all-MiniLM-L6-v2"
    retriever.retrieve_for_clause.return_value = [
        {
            "reference_source": "Sample Reference Template",
            "text": "Liability is capped at 12 months of fees.",
            "similarity_score": 0.88,
            "jurisdiction": "General",
            "illustrative_notice": "Illustrative benchmark only.",
        }
    ]
    agent = ComparisonAgent(llm_service=llm_service, retriever=retriever)
    clause = _sample_clause()
    cls = ClauseClassification(
        clause_id="C1",
        category="Liability",
        confidence=0.95,
        description="Limits liability to 12 months of fees.",
        classification_source="gemini",
    )

    comparisons, retrieved_map, mode = asyncio.run(
        agent.acompare_clauses([clause], [cls])
    )

    assert mode == "gemini"
    assert agent.last_run_meta["fallback_used"] is False
    assert agent.last_run_meta["gemini_status"] == "ok"
    assert len(comparisons) == 1
    assert comparisons[0].analysis_source == "gemini"
    assert comparisons[0].illustrative_notice == "Illustrative benchmark only."
    assert comparisons[0].insufficient_evidence is False
    assert "C1" in retrieved_map


def test_aassess_clauses_returns_gemini_mode_and_scoring_breakdown():
    llm_service = MagicMock()
    llm_service.is_available = True
    llm_service.ainvoke_structured = AsyncMock(
        return_value=GeminiBatchRiskAssessment(
            findings=[
                GeminiSingleRiskAssessment(
                    clause_id="C1",
                    risk_title="Liability Cap Review",
                    factors=RiskFactorInputs(
                        severity=45.0,
                        unfavorable_wording=35.0,
                        missing_protections=50.0,
                        ambiguity=20.0,
                    ),
                    explanation="Liability is capped at 12 months of fees.",
                    potential_impact="Recovery above annual fees is barred.",
                    suggested_action="Verify carve-outs for gross negligence.",
                    finding_type="detected_risk",
                )
            ]
        )
    )
    agent = RiskAgent(llm_service=llm_service)
    clause = _sample_clause()
    cls = ClauseClassification(
        clause_id="C1",
        category="Liability",
        confidence=0.95,
        description="Limits liability to 12 months of fees.",
        classification_source="gemini",
    )

    findings, mode = asyncio.run(agent.aassess_clauses([clause], [cls]))

    assert mode == "gemini"
    assert agent.last_run_meta["fallback_used"] is False
    assert agent.last_run_meta["gemini_status"] == "ok"
    assert len(findings) == 1
    assert findings[0].gemini_status == "ok"
    assert findings[0].analysis_source == "gemini"
    assert findings[0].scoring_breakdown
    assert "severity" in findings[0].scoring_breakdown


def test_async_metadata_unpacks_classify_llm_exception_tuple():
    llm_service = MagicMock()
    llm_service.is_available = True
    llm_service.ainvoke_structured = AsyncMock(
        side_effect=LLMInvocationError("rate_limited", "429 rate limit exceeded")
    )
    agent = MetadataAgent(llm_service=llm_service)

    metadata = asyncio.run(
        agent.aextract_metadata(
            full_text="This Service Agreement is entered into by Alpha Corp and Beta LLC.",
            clauses=[],
            document_id="DOC-ASYNC1",
            filename="service.pdf",
        )
    )

    assert metadata is not None
    assert agent.last_run_meta["fallback_used"] is True
    assert isinstance(agent.last_run_meta["gemini_status"], str)
    assert agent.last_run_meta["gemini_status"] == "rate_limited"
    assert isinstance(agent.last_run_meta["fallback_reason"], str)
    assert "429 rate limit exceeded" in agent.last_run_meta["fallback_reason"]
