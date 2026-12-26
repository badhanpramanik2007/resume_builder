from io import BytesIO
import re
from xml.sax.saxutils import escape

from flask import Flask, render_template, request, send_file
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    HRFlowable,
)
from reportlab.lib.units import inch

app = Flask(__name__)


def build_resume_pdf(data: dict) -> BytesIO:
    """Generate a clean, single-column ATS-friendly PDF resume in memory."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=0.6 * inch,
        leftMargin=0.6 * inch,
        topMargin=0.5 * inch,
        bottomMargin=0.5 * inch,
    )

    styles = getSampleStyleSheet()
    name_style = ParagraphStyle(
        "NameStyle",
        parent=styles["Heading1"],
        fontSize=20,
        leading=24,
        textColor=colors.HexColor("#111827"),
        spaceAfter=2,
        alignment=1,  # Centered
    )
    contact_style = ParagraphStyle(
        "ContactStyle",
        parent=styles["Normal"],
        fontSize=9.5,
        leading=13,
        textColor=colors.HexColor("#4B5563"),
        spaceAfter=8,
        alignment=1,
    )
    section_style = ParagraphStyle(
        "SectionStyle",
        parent=styles["Heading2"],
        fontSize=11,
        leading=14,
        textColor=colors.HexColor("#1F2937"),
        spaceBefore=10,
        spaceAfter=3,
    )
    body_style = ParagraphStyle(
        "BodyStyle",
        parent=styles["Normal"],
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#111827"),
    )

    story = []

    # Header
    full_name = str(data.get("full_name", "")).strip() or "Your Name"
    story.append(Paragraph(escape(full_name.upper()), name_style))

    contact_parts = [
        str(p).strip()
        for p in [
            data.get("email", ""),
            data.get("phone", ""),
            data.get("location", ""),
            data.get("linkedin", ""),
            data.get("github", ""),
        ]
        if str(p).strip()
    ]
    if contact_parts:
        story.append(
            Paragraph(escape(" | ".join(contact_parts)), contact_style)
        )

    def add_section(title: str, content: str, as_bullets: bool = False):
        text = str(content).strip()
        if not text:
            return
        story.append(Paragraph(escape(title.upper()), section_style))
        story.append(
            HRFlowable(
                width="100%",
                thickness=0.8,
                color=colors.HexColor("#9CA3AF"),
                spaceAfter=5,
            )
        )
        for line in text.splitlines():
            clean = line.strip()
            if not clean:
                continue
            if as_bullets:
                clean = clean.lstrip("-•* ").strip()
                story.append(
                    Paragraph(f"&bull; {escape(clean)}", body_style)
                )
            else:
                story.append(Paragraph(escape(clean), body_style))
        story.append(Spacer(1, 4))

    add_section("Professional Summary", data.get("summary", ""))
    add_section("Education", data.get("education", ""))
    add_section("Technical Skills", data.get("skills", ""))
    add_section("Projects", data.get("projects", ""), as_bullets=True)
    add_section("Experience & Achievements", data.get("experience", ""), as_bullets=True)

    doc.build(story)
    buffer.seek(0)
    return buffer


@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")


@app.route("/generate", methods=["POST"])
def generate():
    form_data = request.form.to_dict()
    full_name = str(form_data.get("full_name", "")).strip()
    email = str(form_data.get("email", "")).strip()
    if not full_name or not email:
        return "Full name and email are required.", 400

    pdf_buffer = build_resume_pdf(form_data)
    safe_name = re.sub(r"[^\w.-]+", "_", full_name, flags=re.UNICODE).strip(
        "._"
    )
    if not safe_name:
        safe_name = "resume"

    return send_file(
        pdf_buffer,
        as_attachment=True,
        download_name=f"{safe_name}_Resume.pdf",
        mimetype="application/pdf",
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
