"""
PDF generation utilities for CareerCraft.
Generates professionally formatted PDFs for cover letters, study plans,
and interview summaries with CareerCraft branding.
"""

from fpdf import FPDF
from datetime import datetime


def _safe_text(text: str) -> str:
    """Sanitize text for PDF output (latin-1 compatible)."""
    if not text:
        return ""
    # Remove markdown bold/italic markers
    text = text.replace("**", "").replace("__", "")
    # Replace common unicode characters with latin-1 equivalents
    replacements = {
        "\u2018": "'", "\u2019": "'",   # smart single quotes
        "\u201c": '"', "\u201d": '"',   # smart double quotes
        "\u2013": "-", "\u2014": "--",  # en/em dashes
        "\u2026": "...",                # ellipsis
        "\u2022": "*",                  # bullet
        "\u00a0": " ",                  # non-breaking space
        "\u2028": "\n", "\u2029": "\n", # line/paragraph separators
        "\u200b": "",                   # zero-width space
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    # Encode to latin-1, replacing anything unsupported with '?'
    try:
        text = text.encode("latin-1", "replace").decode("latin-1")
    except Exception:
        pass
    return text


class CareerCraftPDF(FPDF):
    """Custom PDF class with CareerCraft branding."""

    def __init__(self, doc_title: str = "Document"):
        super().__init__()
        self._doc_title = doc_title
        self.set_auto_page_break(auto=True, margin=22)

    def header(self):
        # Deep indigo header background
        self.set_fill_color(26, 35, 126)
        self.rect(0, 0, 210, 26, "F")
        # Bright blue accent line
        self.set_fill_color(41, 98, 255)
        self.rect(0, 26, 210, 2, "F")

        # Brand name
        self.set_y(5)
        self.set_font("Helvetica", "B", 16)
        self.set_text_color(255, 255, 255)
        self.cell(0, 8, "   CareerCraft AI", ln=True)
        self.set_font("Helvetica", "", 8)
        self.set_text_color(180, 190, 230)
        self.cell(0, 5, "   AI-Powered Career Preparation Platform", ln=True)

        self.set_y(34)

    def footer(self):
        self.set_y(-18)
        self.set_draw_color(200, 200, 200)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(3)
        self.set_font("Helvetica", "I", 7)
        self.set_text_color(150, 150, 150)
        self.cell(95, 8, f"CareerCraft AI  |  {datetime.now().strftime('%B %d, %Y')}", align="L")
        self.cell(95, 8, f"Page {self.page_no()}/{{nb}}", align="R")

    def section_title(self, title: str):
        """Render a styled section title with underline accent."""
        self.ln(3)
        self.set_font("Helvetica", "B", 14)
        self.set_text_color(26, 35, 126)
        self.cell(0, 10, _safe_text(title), ln=True)
        self.set_draw_color(41, 98, 255)
        self.set_line_width(0.4)
        self.line(10, self.get_y(), 80, self.get_y())
        self.ln(4)

    def sub_section(self, title: str):
        """Render a sub-section header."""
        self.set_font("Helvetica", "B", 11)
        self.set_text_color(41, 98, 255)
        self.cell(0, 7, _safe_text(title), ln=True)

    def body_text(self, text: str, size: int = 10):
        """Render body text with comfortable line spacing."""
        self.set_font("Helvetica", "", size)
        self.set_text_color(50, 50, 50)
        self.multi_cell(0, 5.5, _safe_text(text))

    def label_value(self, label: str, value: str):
        """Render a label: value pair inline."""
        self.set_font("Helvetica", "B", 9)
        self.set_text_color(100, 100, 100)
        self.cell(35, 6, _safe_text(label + ":"))
        self.set_font("Helvetica", "", 9)
        self.set_text_color(50, 50, 50)
        self.cell(0, 6, _safe_text(value), ln=True)


# ── Cover Letter ──────────────────────────────────────────────

def generate_cover_letter_pdf(letter_text: str, tone: str = "") -> bytes:
    """Generate a branded PDF for a cover letter."""
    pdf = CareerCraftPDF("Cover Letter")
    pdf.alias_nb_pages()
    pdf.add_page()

    pdf.section_title("Cover Letter")

    if tone:
        pdf.label_value("Tone", tone.title())
    pdf.label_value("Generated", datetime.now().strftime("%B %d, %Y at %I:%M %p"))
    pdf.ln(6)

    pdf.body_text(letter_text, size=11)

    return bytes(pdf.output())


# ── Study Plan ────────────────────────────────────────────────

def generate_study_plan_pdf(plan: list) -> bytes:
    """Generate a branded PDF for a study plan with grouped resources."""
    pdf = CareerCraftPDF("Study Plan")
    pdf.alias_nb_pages()
    pdf.add_page()

    pdf.section_title("Personalized Study Plan")

    # Summary line
    total_resources = sum(len(item.get("materials", [])) for item in plan)
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(80, 80, 80)
    pdf.cell(0, 6, _safe_text(
        f"{len(plan)} skill(s)  |  {total_resources} total resources"
    ), ln=True)
    pdf.ln(4)

    difficulty_labels = {
        "beginner": "Beginner",
        "intermediate": "Intermediate",
        "advanced": "Advanced",
    }
    type_icons = {
        "Documentation": "[Docs]",
        "Video": "[Video]",
        "Course": "[Course]",
        "Article": "[Article]",
        "Practice": "[Practice]",
    }

    for item in plan:
        skill = item.get("skill", "Unknown")
        materials = item.get("materials", [])

        # Skill header with light background
        pdf.set_fill_color(235, 240, 255)
        pdf.rect(10, pdf.get_y(), 190, 8, "F")
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(26, 35, 126)
        pdf.cell(0, 8, _safe_text(f"  {skill.title()}  ({len(materials)} resources)"), ln=True)
        pdf.ln(2)

        if not materials:
            pdf.set_font("Helvetica", "I", 9)
            pdf.set_text_color(150, 150, 150)
            pdf.cell(0, 5, "  No resources found for this skill.", ln=True)
            pdf.ln(4)
            continue

        for mat in materials:
            title = mat.get("title", "Untitled")
            url = mat.get("url", "")
            rtype = mat.get("type", "Article")
            difficulty = mat.get("difficulty", "beginner")
            source = mat.get("source", "")

            type_label = type_icons.get(rtype, "[Link]")
            diff_label = difficulty_labels.get(difficulty, "Beginner")

            # Resource title
            pdf.set_font("Helvetica", "B", 9)
            pdf.set_text_color(50, 50, 50)
            pdf.cell(0, 5, _safe_text(f"    {type_label}  {title}"), ln=True)

            # Metadata
            meta = f"         {diff_label}"
            if source:
                meta += f"  |  {source}"
            pdf.set_font("Helvetica", "", 8)
            pdf.set_text_color(120, 120, 120)
            pdf.cell(0, 4, _safe_text(meta), ln=True)

            # Clickable URL
            if url:
                pdf.set_font("Helvetica", "U", 8)
                pdf.set_text_color(41, 98, 255)
                display_url = url if len(url) <= 80 else url[:77] + "..."
                pdf.cell(0, 4, _safe_text(f"         {display_url}"), ln=True, link=url)

            pdf.ln(1)

        pdf.ln(3)

    return bytes(pdf.output())


# ── Interview Summary ─────────────────────────────────────────

def generate_interview_summary_pdf(
    scores: list,
    chat_history: list,
    interview_type: str = "",
) -> bytes:
    """Generate a branded PDF for an interview performance summary."""
    type_label = f"{interview_type.title()} " if interview_type else ""
    pdf = CareerCraftPDF(f"{type_label}Interview Summary")
    pdf.alias_nb_pages()
    pdf.add_page()

    pdf.section_title(f"{type_label}Mock Interview Summary")

    if not scores:
        pdf.body_text("No questions were answered in this session.")
        return bytes(pdf.output())

    # ── Overall Metrics ──
    avg_score = sum(s["rating"] for s in scores) / len(scores)
    if avg_score >= 8:
        perf = "Excellent"
    elif avg_score >= 6:
        perf = "Good"
    elif avg_score >= 4:
        perf = "Needs Work"
    else:
        perf = "Keep Practicing"

    # Metrics box with light background
    pdf.set_fill_color(240, 243, 255)
    y_start = pdf.get_y()
    pdf.rect(10, y_start, 190, 18, "F")
    pdf.set_y(y_start + 3)

    col_w = 63
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_text_color(26, 35, 126)
    pdf.cell(col_w, 5, f"  Avg Score: {avg_score:.1f}/10", align="L")
    pdf.cell(col_w, 5, f"Questions: {len(scores)}", align="C")
    pdf.cell(col_w, 5, f"Performance: {perf}", align="R")
    pdf.ln(18)

    # ── Per-Question Breakdown ──
    pdf.sub_section("Question-by-Question Breakdown")
    pdf.ln(2)

    for s in scores:
        rating = s["rating"]
        if rating >= 7:
            pdf.set_text_color(34, 139, 34)   # green
            icon = "[GOOD]"
        elif rating >= 5:
            pdf.set_text_color(180, 140, 0)    # amber
            icon = "[OK]"
        else:
            pdf.set_text_color(200, 50, 50)    # red
            icon = "[WEAK]"

        pdf.set_font("Helvetica", "B", 9)
        pdf.cell(0, 5.5, _safe_text(
            f"  {icon}  Q{s['q_num']}  [{s['topic']}]:  {rating}/10"
        ), ln=True)

    pdf.ln(4)

    # ── Topic Averages ──
    topic_groups = {}
    for s in scores:
        topic_groups.setdefault(s["topic"], []).append(s["rating"])

    if len(topic_groups) > 1:
        pdf.sub_section("Scores by Topic")
        pdf.ln(2)
        for topic, ratings in topic_groups.items():
            avg = sum(ratings) / len(ratings)
            pdf.set_font("Helvetica", "", 9)
            pdf.set_text_color(50, 50, 50)
            pdf.cell(0, 5.5, _safe_text(
                f"  {topic}:  {avg:.1f}/10  ({len(ratings)} question{'s' if len(ratings) != 1 else ''})"
            ), ln=True)
        pdf.ln(4)

    # ── Full Transcript ──
    if chat_history:
        pdf.add_page()
        pdf.section_title("Full Interview Transcript")

        for msg in chat_history:
            role = msg.get("role", "")
            content = msg.get("content", "")
            if role not in ("user", "assistant"):
                continue

            if role == "assistant":
                pdf.set_font("Helvetica", "B", 9)
                pdf.set_text_color(26, 35, 126)
                pdf.cell(0, 5, "Interviewer:", ln=True)
            else:
                pdf.set_font("Helvetica", "B", 9)
                pdf.set_text_color(50, 50, 50)
                pdf.cell(0, 5, "You:", ln=True)

            pdf.set_font("Helvetica", "", 9)
            pdf.set_text_color(80, 80, 80)
            pdf.multi_cell(0, 4.5, _safe_text(content))
            pdf.ln(2)

    return bytes(pdf.output())


# ── LinkedIn Optimization ─────────────────────────────────────

def generate_linkedin_pdf(optimization_data: dict) -> bytes:
    """Generate a branded PDF for LinkedIn profile optimization suggestions."""
    pdf = CareerCraftPDF("LinkedIn Optimization")
    pdf.alias_nb_pages()
    pdf.add_page()

    pdf.section_title("LinkedIn Profile Optimization")
    pdf.label_value("Generated", datetime.now().strftime("%B %d, %Y at %I:%M %p"))
    pdf.ln(4)

    # ── Headline Suggestions ──
    headlines = optimization_data.get("headline_suggestions", [])
    if headlines:
        pdf.sub_section("Headline Suggestions")
        pdf.ln(2)
        for i, h in enumerate(headlines, 1):
            pdf.set_font("Helvetica", "B", 10)
            pdf.set_text_color(50, 50, 50)
            pdf.cell(0, 6, _safe_text(f"  Option {i}:  {h}"), ln=True)
        pdf.ln(4)

    # ── Optimized About Section ──
    about = optimization_data.get("about_optimized", "")
    if about:
        pdf.sub_section("Optimized About Section")
        pdf.ln(2)
        pdf.body_text(about)
        pdf.ln(2)

        about_kw = optimization_data.get("about_keywords_added", [])
        if about_kw:
            pdf.set_font("Helvetica", "B", 9)
            pdf.set_text_color(34, 139, 34)
            pdf.cell(0, 6, _safe_text(
                f"  Keywords injected: {', '.join(about_kw)}"
            ), ln=True)
        pdf.ln(4)

    # ── Optimized Experience Section ──
    experience = optimization_data.get("experience_optimized", "")
    if experience:
        pdf.sub_section("Optimized Experience Section")
        pdf.ln(2)
        pdf.body_text(experience)
        pdf.ln(2)

        exp_kw = optimization_data.get("experience_keywords_added", [])
        if exp_kw:
            pdf.set_font("Helvetica", "B", 9)
            pdf.set_text_color(34, 139, 34)
            pdf.cell(0, 6, _safe_text(
                f"  Keywords injected: {', '.join(exp_kw)}"
            ), ln=True)
        pdf.ln(4)

    # ── General Tips ──
    tips = optimization_data.get("general_tips", [])
    if tips:
        pdf.sub_section("General Profile Tips")
        pdf.ln(2)
        for tip in tips:
            pdf.set_font("Helvetica", "", 9)
            pdf.set_text_color(50, 50, 50)
            pdf.cell(0, 5.5, _safe_text(f"  *  {tip}"), ln=True)
        pdf.ln(4)

    return bytes(pdf.output())
