"""ReportLab PDF report generation service for LegalEase."""

import re
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape


logger = logging.getLogger(__name__)

from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from backend.config import LEGAL_DISCLAIMER


NAVY = colors.HexColor("#0F2744")
BLUE = colors.HexColor("#1D4ED8")
LIGHT_BG = colors.HexColor("#F1F5F9")
BORDER = colors.HexColor("#CBD5E1")
TEXT_DARK = colors.HexColor("#0F172A")
TEXT_MUTED = colors.HexColor("#475569")

RISK_COLORS = {
    "no_notable_risk": colors.HexColor("#475569"),
    "uncertain": colors.HexColor("#7C3AED"),
    "low": colors.HexColor("#16A34A"),
    "medium": colors.HexColor("#CA8A04"),
    "high": colors.HexColor("#EA580C"),
    "critical": colors.HexColor("#DC2626"),
}


def _resolve_pdf_fonts() -> tuple[str, str, str]:
    """Register a Unicode TTF font family when available, else fallback to Helvetica."""
    candidates = [
        (
            "LegalEaseSans",
            Path(r"C:\Windows\Fonts\segoeui.ttf"),
            Path(r"C:\Windows\Fonts\segoeuib.ttf"),
            Path(r"C:\Windows\Fonts\segoeuii.ttf"),
        ),
        (
            "LegalEaseArial",
            Path(r"C:\Windows\Fonts\arial.ttf"),
            Path(r"C:\Windows\Fonts\arialbd.ttf"),
            Path(r"C:\Windows\Fonts\ariali.ttf"),
        ),
        (
            "LegalEaseDejaVu",
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf"),
        ),
    ]
    registered = set(pdfmetrics.getRegisteredFontNames())
    for family, reg_path, bold_path, italic_path in candidates:
        if reg_path.exists() and bold_path.exists():
            try:
                reg_name = family
                bold_name = f"{family}-Bold"
                ital_name = f"{family}-Italic"
                if reg_name not in registered:
                    pdfmetrics.registerFont(TTFont(reg_name, str(reg_path)))
                if bold_name not in registered:
                    pdfmetrics.registerFont(TTFont(bold_name, str(bold_path)))
                if italic_path.exists() and ital_name not in registered:
                    pdfmetrics.registerFont(TTFont(ital_name, str(italic_path)))
                    pdfmetrics.registerFontFamily(
                        family,
                        normal=reg_name,
                        bold=bold_name,
                        italic=ital_name,
                    )
                else:
                    ital_name = reg_name
                    pdfmetrics.registerFontFamily(
                        family,
                        normal=reg_name,
                        bold=bold_name,
                    )
                return reg_name, bold_name, ital_name
            except Exception:
                continue
    return "Helvetica", "Helvetica-Bold", "Helvetica-Oblique"


BODY_FONT, BOLD_FONT, ITALIC_FONT = _resolve_pdf_fonts()


def _safe_get(d: Any, *keys: str, default: Any = None) -> Any:
    """Safely traverse nested dicts/lists, returning `default` on any miss or type error."""
    if not isinstance(d, dict):
        return default
    for key in keys:
        try:
            d = d[key]
        except (KeyError, TypeError, IndexError):
            return default
    return d if d is not None else default


def _safe(value: Any) -> str:
    return escape(str(value or "")).replace("\n", "<br/>")


def _format_loc(item: dict[str, Any], short: bool = False) -> str:
    if not isinstance(item, dict):
        return "Unknown"
    if item.get("location_type") == "docx_paragraph" or item.get("page_number") is None:
        pidx = item.get("paragraph_index")
        sec = item.get("section_title")
        if pidx and sec and not short:
            return f"Para {pidx} (§ {sec[:20]})"
        return f"Para {pidx}" if pidx else "DOCX"
    start = item.get("page_number")
    end = item.get("end_page_number")
    if end and end != start:
        return f"p.{start}-{end}"
    return f"Page {start}"


_MD_BOLD = re.compile(r"\*\*(.+?)\*\*")
_MD_ITALIC = re.compile(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])")
_MD_CODE = re.compile(r"`([^`]+)`")
_MD_BULLET = re.compile(r"^(\s*)[*\-\u2022]\s+(.*)$")
_MD_NUMBERED = re.compile(r"^(\s*)(\d+)[.)]\s+(.*)$")
_MD_HEADING = re.compile(r"^(#{1,6})\s+(.*)$")


def _md_inline(text: str) -> str:
    """Escape text for ReportLab, then turn **bold**, *italic* and `code` into markup."""
    out = escape(text)
    out = _MD_BOLD.sub(r"<b>\1</b>", out)
    out = _MD_ITALIC.sub(r"<i>\1</i>", out)
    out = _MD_CODE.sub(r"\1", out)
    return out


def _markdown_to_flowables(text: str, body_style, heading_style) -> list[Any]:
    """Render the LLM's markdown summary (headings, bullets, numbered lists, emphasis) as PDF flowables."""
    bullet_style = ParagraphStyle("LegalBullet", parent=body_style, leftIndent=14, bulletIndent=4, spaceAfter=3)
    nested_style = ParagraphStyle("LegalBulletNested", parent=bullet_style, leftIndent=28, bulletIndent=18)
    flowables: list[Any] = []
    paragraph_lines: list[str] = []

    def flush() -> None:
        if paragraph_lines:
            flowables.append(Paragraph("<br/>".join(_md_inline(l) for l in paragraph_lines), body_style))
            paragraph_lines.clear()

    for raw in text.splitlines():
        line = raw.rstrip()
        stripped = line.strip()
        if not stripped or stripped in {"*", "-", "---", "***"}:
            flush()
            continue
        if m := _MD_HEADING.match(stripped):
            flush()
            flowables.append(Paragraph(_md_inline(m.group(2).strip("* ")), heading_style))
        elif m := _MD_BULLET.match(line):
            flush()
            style = nested_style if len(m.group(1).expandtabs(4)) >= 2 else bullet_style
            flowables.append(Paragraph(_md_inline(m.group(2)), style, bulletText="\u2022"))
        elif m := _MD_NUMBERED.match(line):
            flush()
            flowables.append(Paragraph(_md_inline(m.group(3)), bullet_style, bulletText=f"{m.group(2)}."))
        else:
            paragraph_lines.append(stripped)
    flush()
    return flowables


def _draw_header_footer(canvas, doc, document_id: str) -> None:
    canvas.saveState()
    width, height = LETTER

    # Header bar
    canvas.setStrokeColor(BORDER)
    canvas.setLineWidth(0.6)
    canvas.line(0.65 * inch, height - 0.55 * inch, width - 0.65 * inch, height - 0.55 * inch)
    canvas.setFont(BOLD_FONT, 9)
    canvas.setFillColor(NAVY)
    canvas.drawString(0.65 * inch, height - 0.45 * inch, "LegalEase | Contract Intelligence & Risk Report")
    canvas.setFont(BODY_FONT, 8.5)
    canvas.setFillColor(TEXT_MUTED)
    canvas.drawRightString(width - 0.65 * inch, height - 0.45 * inch, f"Document ID: {document_id}")

    # Footer
    canvas.line(0.65 * inch, 0.55 * inch, width - 0.65 * inch, 0.55 * inch)
    canvas.setFont(BODY_FONT, 8)
    canvas.setFillColor(TEXT_MUTED)
    canvas.drawString(
        0.65 * inch,
        0.38 * inch,
        "Informational screening output only — not legal advice.",
    )
    canvas.drawRightString(width - 0.65 * inch, 0.38 * inch, f"Page {doc.page}")
    canvas.restoreState()


def generate_analysis_pdf(
    output_path: Path,
    document_meta: dict[str, Any],
    overview: dict[str, Any],
    executive_summary: str,
    clauses: list[dict[str, Any]],
    risk_results: list[dict[str, Any]],
    comparisons: list[dict[str, Any]],
    missing_clauses: dict[str, Any],
    verification_summary: dict[str, Any] | None = None,
) -> Path:
    """Build a structured, multi-section LegalEase PDF report using ReportLab."""
    # Defensive normalisation — guard against None or wrong types from callers
    if not isinstance(document_meta, dict):
        logger.warning("generate_analysis_pdf: document_meta is not a dict (%r), using {}", type(document_meta))
        document_meta = {}
    if not isinstance(overview, dict):
        logger.warning("generate_analysis_pdf: overview is not a dict (%r), using {}", type(overview))
        overview = {}
    if not isinstance(executive_summary, str):
        executive_summary = str(executive_summary or "")
    if not isinstance(clauses, list):
        logger.warning("generate_analysis_pdf: clauses is not a list (%r), using []", type(clauses))
        clauses = []
    if not isinstance(risk_results, list):
        logger.warning("generate_analysis_pdf: risk_results is not a list (%r), using []", type(risk_results))
        risk_results = []
    if not isinstance(comparisons, list):
        logger.warning("generate_analysis_pdf: comparisons is not a list (%r), using []", type(comparisons))
        comparisons = []
    if not isinstance(missing_clauses, dict):
        logger.warning("generate_analysis_pdf: missing_clauses is not a dict (%r), using {}", type(missing_clauses))
        missing_clauses = {}
    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc_id = document_meta.get("document_id", "UNKNOWN")

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "LegalTitle",
        parent=styles["Title"],
        fontName=BOLD_FONT,
        fontSize=20,
        textColor=NAVY,
        spaceAfter=6,
    )
    subtitle_style = ParagraphStyle(
        "LegalSubtitle",
        parent=styles["Normal"],
        fontName=BODY_FONT,
        fontSize=10,
        textColor=TEXT_MUTED,
        spaceAfter=14,
    )
    section_style = ParagraphStyle(
        "LegalSection",
        parent=styles["Heading2"],
        fontName=BOLD_FONT,
        fontSize=13,
        textColor=NAVY,
        spaceBefore=12,
        spaceAfter=6,
    )
    sub_section_style = ParagraphStyle(
        "LegalSubSection",
        parent=styles["Heading3"],
        fontName=BOLD_FONT,
        fontSize=10.5,
        textColor=NAVY,
        spaceBefore=8,
        spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "LegalBody",
        parent=styles["BodyText"],
        fontName=BODY_FONT,
        fontSize=9.5,
        leading=13.5,
        textColor=TEXT_DARK,
        spaceAfter=6,
    )
    small_style = ParagraphStyle(
        "LegalSmall",
        parent=styles["BodyText"],
        fontName=BODY_FONT,
        fontSize=8.5,
        leading=11.5,
        textColor=TEXT_MUTED,
        spaceAfter=4,
    )

    story: list[Any] = []

    # 1. LegalEase Branding
    story.append(Paragraph("LegalEase Contract Risk &amp; Intelligence Report", title_style))
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    story.append(
        Paragraph(
            f"Generated {generated_at} &nbsp;|&nbsp; Prototype Screening Report",
            subtitle_style,
        )
    )

    # 2. Document Details
    story.append(Paragraph("1. Document Details", section_style))
    page_disp = (
        "DOCX paragraphs (no fixed pages)"
        if str(document_meta.get("file_type", "")).lower() == "docx"
        else str(document_meta.get("page_count", 0))
    )
    mode_val = str(document_meta.get("analysis_mode", "deterministic_fallback"))
    llm_stat = str(document_meta.get("gemini_status") or "missing_key")
    fallback_parts: list[str] = []
    for part in str(document_meta.get("fallback_reason") or "").split(";"):
        part = part.strip().rstrip(".")
        if part and part not in fallback_parts:
            fallback_parts.append(part)
    fallback_text = "; ".join(fallback_parts) + "." if fallback_parts else "None"
    details_rows = [
        ["Document ID", str(doc_id), "Filename", str(document_meta.get("filename", ""))],
        [
            "File Type",
            str(document_meta.get("file_type", "")).upper(),
            "Location Scope",
            page_disp,
        ],
        [
            "Contract Type",
            str(document_meta.get("detected_contract_type") or missing_clauses.get("contract_type", "General")),
            "Analysis Mode",
            f"{mode_val} (LLM status: {llm_stat})",
        ],
        [
            "Embeddings",
            str(document_meta.get("embedding_backend") or "deterministic_hash"),
            "Fallback Reason",
            fallback_text,
        ],
    ]
    detail_cell_style = ParagraphStyle("LegalDetailCell", parent=styles["BodyText"], fontName=BODY_FONT, fontSize=8.2, leading=10.5)
    detail_label_style = ParagraphStyle("LegalDetailLabel", parent=detail_cell_style, fontName=BOLD_FONT)
    details_rows = [
        [Paragraph(_safe(cell), detail_label_style if col % 2 == 0 else detail_cell_style) for col, cell in enumerate(row)]
        for row in details_rows
    ]
    details_table = Table(details_rows, colWidths=[1.2 * inch, 2.2 * inch, 1.2 * inch, 2.4 * inch])
    details_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), LIGHT_BG),
                ("BACKGROUND", (2, 0), (2, -1), LIGHT_BG),
                ("FONTNAME", (0, 0), (-1, -1), BODY_FONT),
                ("FONTNAME", (0, 0), (0, -1), BOLD_FONT),
                ("FONTNAME", (2, 0), (2, -1), BOLD_FONT),
                ("FONTSIZE", (0, 0), (-1, -1), 8.2),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(details_table)
    story.append(Spacer(1, 8))

    # 3. Overall Risk Overview & 4. Risk Score Distribution
    story.append(Paragraph("2. Overall Risk Overview &amp; Distribution", section_style))
    overall_score = overview.get("overall_risk_score", 0.0)
    overall_level = str(overview.get("overall_risk_level", "no_notable_risk")).replace("_", " ").upper()
    overview_rows = [
        ["Overall Illustrative Risk Score", "Overall Screening Level", "Total Clauses"],
        [f"{overall_score} / 100", overall_level, str(overview.get("total_clauses", len(clauses)))],
    ]
    overview_table = Table(overview_rows, colWidths=[2.4 * inch, 2.3 * inch, 2.3 * inch])
    overview_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, -1), BOLD_FONT),
                ("FONTSIZE", (0, 0), (-1, -1), 9.5),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(overview_table)
    story.append(Spacer(1, 6))

    dist_rows = [
        ["Screening Classification", "Score / Meaning", "Clause Count"],
        ["Critical Risk", "80 – 100 (Detected Risk)", str(overview.get("critical_count", 0))],
        ["High Risk", "60 – 79 (Detected Risk)", str(overview.get("high_count", 0))],
        ["Medium Risk", "30 – 59 (Detected Risk)", str(overview.get("medium_count", 0))],
        ["Low Risk", "0 – 29 (Detected Risk)", str(overview.get("low_count", 0))],
        ["Uncertain / Review", "Ambiguous or Low Confidence (Unscored)", str(overview.get("uncertain_count", 0))],
        ["No Notable Pattern", "Routine Terms Matched No Flags (Unscored)", str(overview.get("no_notable_risk_count", 0))],
    ]
    dist_table = Table(dist_rows, colWidths=[2.2 * inch, 3.0 * inch, 1.8 * inch])
    dist_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), BLUE),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, -1), BODY_FONT),
                ("FONTNAME", (0, 0), (-1, 0), BOLD_FONT),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("ALIGN", (2, 0), (2, -1), "CENTER"),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
                ("PADDING", (0, 0), (-1, -1), 5),
                ("TEXTCOLOR", (0, 1), (0, 1), RISK_COLORS["critical"]),
                ("TEXTCOLOR", (0, 2), (0, 2), RISK_COLORS["high"]),
                ("TEXTCOLOR", (0, 3), (0, 3), RISK_COLORS["medium"]),
                ("TEXTCOLOR", (0, 4), (0, 4), RISK_COLORS["low"]),
                ("TEXTCOLOR", (0, 5), (0, 5), RISK_COLORS["uncertain"]),
                ("TEXTCOLOR", (0, 6), (0, 6), RISK_COLORS["no_notable_risk"]),
                ("FONTNAME", (0, 1), (0, 6), BOLD_FONT),
            ]
        )
    )
    story.append(dist_table)
    story.append(
        Paragraph(
            _safe(overview.get("scoring_limitations") or overview.get("scoring_note", "Illustrative screening scores only.")),
            small_style,
        )
    )

    # Evidence Verification Summary
    if verification_summary and isinstance(verification_summary, dict):
        all_ver = bool(verification_summary.get("all_verified", False))
        ver_status = "All Cited Evidence Verified" if all_ver else "Evidence Verification Warnings Detected"
        story.append(Spacer(1, 4))
        story.append(Paragraph(f"Evidence Verification ({ver_status})", sub_section_style))

        r_info = verification_summary.get("risks", {})
        c_info = verification_summary.get("comparisons", {})
        m_info = verification_summary.get("metadata", {})
        ms_info = verification_summary.get("missing_clauses", {})

        ver_rows = [
            ["Verification Category", "Total Items", "Verified Grounded", "Status"],
            ["Risk Findings", str(r_info.get("total", len(risk_results))), str(r_info.get("verified", 0)), "Verified" if r_info.get("unverified", 0) == 0 else f"{r_info.get('unverified', 0)} Unverified"],
            ["Reference Comparisons", str(c_info.get("total", len(comparisons))), str(c_info.get("verified", 0)), "Verified" if c_info.get("unverified", 0) == 0 else f"{c_info.get('unverified', 0)} Unverified"],
            ["Contract Metadata Fields", str(m_info.get("total", 0)), str(m_info.get("verified", 0)), "Verified" if m_info.get("unverified", 0) == 0 else f"{m_info.get('unverified', 0)} Unverified"],
            ["Missing Clause Checklist", str(ms_info.get("total", 0)), str(ms_info.get("verified", 0)), "Verified" if ms_info.get("unverified", 0) == 0 else f"{ms_info.get('unverified', 0)} Unverified"],
        ]
        ver_table = Table(ver_rows, colWidths=[2.4 * inch, 1.4 * inch, 1.8 * inch, 1.4 * inch])
        ver_table.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), BOLD_FONT),
                ("FONTNAME", (0, 1), (-1, -1), BODY_FONT),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("ALIGN", (1, 0), (-1, -1), "CENTER"),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
                ("PADDING", (0, 0), (-1, -1), 4),
            ])
        )
        story.append(ver_table)
        story.append(Spacer(1, 4))

    # 5. Executive Summary
    story.append(Paragraph("3. Executive Summary", section_style))
    story.extend(_markdown_to_flowables(executive_summary, body_style, sub_section_style))

    # 6. Extracted Clause Details
    story.append(PageBreak())
    story.append(Paragraph("4. Extracted Clauses", section_style))
    clause_rows = [["ID", "Location", "Category", "Title & Description"]]
    for cl in clauses:
        desc = cl.get("description") or cl.get("original_text", "")[:160]
        clause_rows.append(
            [
                Paragraph(_safe(cl.get("clause_id")), small_style),
                Paragraph(_safe(_format_loc(cl, short=True)), small_style),
                Paragraph(_safe(cl.get("category")), small_style),
                Paragraph(f"<b>{_safe(cl.get('title'))}</b><br/>{_safe(desc)}", small_style),
            ]
        )
    clause_table = Table(clause_rows, colWidths=[0.7 * inch, 0.75 * inch, 1.3 * inch, 4.25 * inch], repeatRows=1)
    clause_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, -1), BODY_FONT),
                ("FONTNAME", (0, 0), (-1, 0), BOLD_FONT),
                ("FONTSIZE", (0, 0), (-1, 0), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(clause_table)

    # 7. Risk Assessment
    story.append(Paragraph("5. Detailed Risk Assessment", section_style))
    for rf in risk_results:
        level = str(rf.get("risk_level", "no_notable_risk")).lower().replace("_", " ").upper()
        verified_tag = "Verified" if rf.get("verified", True) else "Unverified"
        score_part = f" | Score: {rf.get('risk_score')}/100" if rf.get("risk_score") is not None else " | Unscored"
        loc_label = _format_loc(rf)
        story.append(
            Paragraph(
                f"<b>{_safe(rf.get('clause_id'))} — {_safe(rf.get('risk_title'))}</b> "
                f"[{level}{score_part} | {loc_label} | {verified_tag}]",
                body_style,
            )
        )
        story.append(Paragraph(f"<b>Explanation:</b> {_safe(rf.get('explanation'))}", small_style))
        story.append(Paragraph(f"<b>Potential Impact:</b> {_safe(rf.get('potential_impact'))}", small_style))
        story.append(Paragraph(f"<b>Suggested Action:</b> {_safe(rf.get('suggested_action'))}", small_style))
        story.append(Spacer(1, 4))

    # 8. Reference Template Comparisons
    story.append(Paragraph("6. Reference Template Comparisons (Illustrative Only)", section_style))
    if comparisons:
        for comp in comparisons:
            if not isinstance(comp, dict):
                continue
            diffs_val = comp.get("differences", [])
            if isinstance(diffs_val, list):
                diffs = "; ".join(str(d) for d in diffs_val)
            else:
                diffs = str(diffs_val or "")
            story.append(
                Paragraph(
                    f"<b>{_safe(comp.get('clause_id'))}</b> vs. <i>{_safe(comp.get('reference_source'))}</i> "
                    f"({_safe(comp.get('jurisdiction'))}): {_safe(diffs)}",
                    small_style,
                )
            )
            story.append(
                Paragraph(
                    f"<b>Recommendation:</b> {_safe(comp.get('recommendation'))}",
                    small_style,
                )
            )
    else:
        story.append(Paragraph("No reference comparisons were generated for this document.", body_style))

    # 9. Missing Clause Categories
    story.append(Paragraph("7. Missing or Uncertain Clause Categories", section_style))
    missing_list = missing_clauses.get("missing_categories", []) if isinstance(missing_clauses, dict) else []
    if missing_list and isinstance(missing_list, list):
        for item in missing_list:
            if isinstance(item, dict):
                story.append(
                    Paragraph(
                        f"<b>{_safe(item.get('category'))}</b> [{_safe(item.get('status'))}]: "
                        f"{_safe(item.get('explanation'))}",
                        small_style,
                    )
                )
    else:
        story.append(Paragraph("All expected checklist categories for this contract type were detected.", body_style))

    # 10. Suggested Review Points & 11. Legal Disclaimer
    story.append(Paragraph("8. Suggested Review Points for Legal Counsel", section_style))
    story.append(
        Paragraph(
            "1. Review all Critical and High findings along with exact page references.<br/>"
            "2. Confirm whether missing categories (such as Dispute Resolution or Data Protection) are needed.<br/>"
            "3. Compare liability caps, indemnity symmetry, and auto-renewal notice terms against commercial tolerances.",
            body_style,
        )
    )

    story.append(Paragraph("9. Legal Disclaimer", section_style))
    story.append(Paragraph(_safe(LEGAL_DISCLAIMER), small_style))

    pdf_doc = SimpleDocTemplate(
        str(output_path),
        pagesize=LETTER,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
    )
    pdf_doc.build(
        story,
        onFirstPage=lambda c, d: _draw_header_footer(c, d, doc_id),
        onLaterPages=lambda c, d: _draw_header_footer(c, d, doc_id),
    )
    return output_path

