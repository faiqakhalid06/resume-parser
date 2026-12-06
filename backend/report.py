from datetime import datetime
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ACCENT = colors.HexColor("#0B7A75")
LINE = colors.HexColor("#D5DDE3")


def build_pdf(job, ranking, hide_names=False):
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, title="Candidate ranking",
                            leftMargin=15 * mm, rightMargin=15 * mm,
                            topMargin=16 * mm, bottomMargin=16 * mm)
    styles = getSampleStyleSheet()
    cell = ParagraphStyle("cell", parent=styles["Normal"], fontSize=9, leading=11)
    small = ParagraphStyle("small", parent=styles["Normal"], fontSize=9, leading=12)

    def label(r, i):
        return f"Candidate {r['id']}" if hide_names else (r["name"] or r["filename"])

    story = [Paragraph(f"Candidate ranking: {escape(job.title)}", styles["Title"]),
             Paragraph(f"Generated {datetime.now():%d %b %Y, %H:%M}", styles["Normal"]),
             Spacer(1, 5 * mm),
             Paragraph("Job requirements", styles["Heading2"]),
             Paragraph(f"Required skills: {escape(', '.join(job.required_skills or []) or 'none')}<br/>"
                       f"Minimum experience: {job.min_years:g} years<br/>"
                       f"Minimum education: {escape(job.min_education)}<br/>"
                       f"Score weights: skills {job.weights.get('skills', 0):g}%, "
                       f"experience {job.weights.get('exp', 0):g}%, "
                       f"education {job.weights.get('edu', 0):g}%, "
                       f"overall fit {job.weights.get('fit', 0):g}%", small),
             Spacer(1, 5 * mm), Paragraph("Ranking", styles["Heading2"])]

    head = ["Rank", "Candidate", "Education", "Years", "Skills matched", "Score", "Shortlist"]
    rows = [head]
    for i, r in enumerate(ranking):
        total = len(r["matched"]) + len(r["missing"])
        rows.append([str(r["rank"] or "-"), Paragraph(escape(label(r, i)), cell),
                     Paragraph(escape(r["education"] or "-"), cell), f"{r['years']:g}",
                     f"{len(r['matched'])} of {total}" if r["score"] is not None else "-",
                     "-" if r["score"] is None else f"{r['score']:.1f}",
                     "Yes" if r["shortlisted"] else ""])
    table = Table(rows, colWidths=[13 * mm, 52 * mm, 28 * mm, 15 * mm, 28 * mm, 17 * mm, 20 * mm],
                  repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), ACCENT), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F4F7F8")]),
        ("GRID", (0, 0), (-1, -1), 0.5, LINE), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
    story += [table, Spacer(1, 6 * mm), Paragraph("Why these scores", styles["Heading2"])]
    for i, r in enumerate(ranking):
        if r["score"] is None:
            continue
        miss = f" Missing: {escape(', '.join(r['missing']))}." if r["missing"] else ""
        story.append(Paragraph(f"<b>{r['rank']}. {escape(label(r, i))}</b> ({r['score']:.1f}). "
                               f"{escape(r['reason'])}{miss}", small))
        story.append(Spacer(1, 2 * mm))
    story.append(Spacer(1, 3 * mm))
    story.append(Paragraph("Scores combine matched skills, experience, education and an AI judgment "
                           "of overall fit. A person should review every result before a decision.",
                           ParagraphStyle("note", parent=small, textColor=colors.HexColor("#586875"))))
    doc.build(story)
    return buf.getvalue()
