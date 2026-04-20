from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    HRFlowable,
    Image as RLImage,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

EXPORTS_DIR = Path(__file__).parent / "exports"
EXPORTS_DIR.mkdir(exist_ok=True)

_STYLES = getSampleStyleSheet()

_TITLE = ParagraphStyle("title", parent=_STYLES["Title"], fontSize=16, spaceAfter=4)
_SUBTITLE = ParagraphStyle("subtitle", parent=_STYLES["Normal"], fontSize=10, textColor=colors.grey, spaceAfter=12)
_H2 = ParagraphStyle("h2", parent=_STYLES["Heading2"], fontSize=12, spaceBefore=14, spaceAfter=4)
_BODY = ParagraphStyle("body", parent=_STYLES["Normal"], fontSize=10, leading=14, spaceAfter=4)
_OPTION = ParagraphStyle("option", parent=_STYLES["Normal"], fontSize=10, leading=13, leftIndent=20)
_ANSWER = ParagraphStyle("answer", parent=_STYLES["Normal"], fontSize=10, leading=13,
                          textColor=colors.HexColor("#1a6b2a"), leftIndent=20)
_EXPLAIN = ParagraphStyle("explain", parent=_STYLES["Normal"], fontSize=9, leading=12,
                           textColor=colors.HexColor("#444444"), leftIndent=20, spaceAfter=8)
_PART_LABEL = ParagraphStyle("part", parent=_STYLES["Normal"], fontSize=10, leading=13,
                              leftIndent=10, fontName="Helvetica-Bold")
_PART_BODY = ParagraphStyle("partbody", parent=_STYLES["Normal"], fontSize=10, leading=13, leftIndent=20)


def _difficulty_color(diff: str) -> str:
    return {"easy": "#2e7d32", "medium": "#e65100", "hard": "#b71c1c"}.get(diff or "", "#555555")


def build_pdf(question_set: dict, include_answers: bool) -> Path:
    title = question_set["title"]
    suffix = "answer-key" if include_answers else "student"
    filename = f"set-{question_set['id']}-{suffix}.pdf"
    filepath = EXPORTS_DIR / filename

    doc = SimpleDocTemplate(
        str(filepath),
        pagesize=letter,
        leftMargin=inch,
        rightMargin=inch,
        topMargin=inch,
        bottomMargin=inch,
    )

    story = []

    # Header
    story.append(Paragraph(title, _TITLE))
    units_str = ", ".join(question_set.get("units", []))
    meta = f"Units: {units_str} | Difficulty: {question_set['difficulty'].title()} | Type: {question_set['q_type'].upper()}"
    story.append(Paragraph(meta, _SUBTITLE))
    if include_answers:
        story.append(Paragraph("ANSWER KEY — For Teacher Use", ParagraphStyle(
            "ak", parent=_STYLES["Normal"], fontSize=10,
            textColor=colors.HexColor("#b71c1c"), fontName="Helvetica-Bold", spaceAfter=12
        )))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.grey))
    story.append(Spacer(1, 12))

    mc_questions = [q for q in question_set["questions"] if q["q_type"] == "mc"]
    frq_questions = [q for q in question_set["questions"] if q["q_type"] == "frq"]

    # ── Multiple Choice ──────────────────────────────────────────────────────
    if mc_questions:
        story.append(Paragraph("Section I: Multiple Choice", _H2))
        story.append(Paragraph(
            "Directions: Select the ONE best answer for each question.",
            ParagraphStyle("dir", parent=_STYLES["Normal"], fontSize=9, textColor=colors.grey, spaceAfter=10)
        ))

        for q in mc_questions:
            diff = q.get("difficulty", "")
            diff_tag = f'<font color="{_difficulty_color(diff)}">[{diff.upper()}]</font> ' if diff else ""
            unit_tag = f'<font color="#555555"><i>({q.get("unit", "")})</i></font> ' if q.get("unit") else ""
            stem_text = f"<b>Q{q['number']}.</b> {diff_tag}{unit_tag}{q['stem']}"
            story.append(Paragraph(stem_text, _BODY))

            if q.get("image_path"):
                img_path = q["image_path"]
                if Path(img_path).exists():
                    from PIL import Image as PILImage
                    with PILImage.open(img_path) as pil:
                        img_w, img_h = pil.size
                    max_w = 4.5 * inch
                    story.append(RLImage(img_path, width=max_w, height=max_w * img_h / img_w))
                    story.append(Spacer(1, 6))

            for label in ("a", "b", "c", "d"):
                opt_text = q.get(f"option_{label}", "")
                if not opt_text:
                    continue
                correct_letter = (q.get("correct") or "").upper()
                if include_answers and label.upper() == correct_letter:
                    story.append(Paragraph(f"<b>({label.upper()}) ✓ {opt_text}</b>", _ANSWER))
                else:
                    story.append(Paragraph(f"({label.upper()})  {opt_text}", _OPTION))

            if include_answers and q.get("explanation"):
                story.append(Paragraph(f"<i>Explanation: {q['explanation']}</i>", _EXPLAIN))

            story.append(Spacer(1, 8))

    # ── Free Response ────────────────────────────────────────────────────────
    if frq_questions:
        story.append(Spacer(1, 12))
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.grey))
        story.append(Paragraph("Section II: Free Response", _H2))
        story.append(Paragraph(
            "Directions: Answer ALL parts of each question. Show your work for full credit.",
            ParagraphStyle("dir2", parent=_STYLES["Normal"], fontSize=9, textColor=colors.grey, spaceAfter=10)
        ))

        for q in frq_questions:
            diff = q.get("difficulty", "")
            diff_tag = f'<font color="{_difficulty_color(diff)}">[{diff.upper()}]</font> ' if diff else ""
            unit_tag = f'<font color="#555555"><i>({q.get("unit", "")})</i></font> ' if q.get("unit") else ""

            total_pts = sum(p.get("points", 0) for p in (q.get("parts") or []))
            pts_tag = f" <font color='#555'><i>({total_pts} points)</i></font>" if total_pts else ""

            story.append(Paragraph(f"<b>FRQ {q['number']}.</b> {diff_tag}{unit_tag}{pts_tag}", _BODY))
            story.append(Paragraph(q["stem"], _BODY))

            for part in (q.get("parts") or []):
                pts = part.get("points", "")
                pts_str = f" <i>({pts} pt{'s' if pts != 1 else ''})</i>" if pts else ""
                story.append(Paragraph(f"<b>({part['part']})</b>{pts_str}  {part['prompt']}", _PART_LABEL))

                if include_answers:
                    story.append(Paragraph(f"<font color='#1a6b2a'><i>{part['model_answer']}</i></font>", _PART_BODY))
                else:
                    # blank lines for student to write
                    story.append(Spacer(1, 40))

            if include_answers and q.get("explanation"):
                story.append(Paragraph(f"<i>Note: {q['explanation']}</i>", _EXPLAIN))

            story.append(Spacer(1, 12))

    doc.build(story)
    return filepath
