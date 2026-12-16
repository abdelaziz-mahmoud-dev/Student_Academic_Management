"""Logic tier - CSV and PDF exports. The PDF uses the faculty letterhead (logos, blue line, swooshes, footer)."""
import csv
from pathlib import Path

from .exceptions import ValidationError

ASSETS = Path(__file__).resolve().parent.parent / "assets"
TRANSCRIPT_HEADERS = ["Semester", "Code", "Title", "Credits", "Mark", "Grade"]
BLUE, NAVY = "#2F6FE8", "#143F73"


def transcript_table(rows):
    return [[r["semester"], r["course_code"], r["title"], r["credits"],
             "" if r["mark"] is None else r["mark"], r["grade"] or ""] for r in rows]


def export_csv(path, headers, rows):
    try:
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(headers)
            w.writerows(rows)
    except OSError as e:
        raise ValidationError(f"Could not write file: {e.strerror}")


def letterhead(c, doc):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    w, h = A4

    def img(name, x, y, width, height):
        p = ASSETS / name
        if p.exists():
            c.drawImage(str(p), x, y, width=width, height=height, mask="auto", preserveAspectRatio=True)

    c.saveState()
    c.setStrokeColor(colors.HexColor(BLUE))
    c.setLineWidth(5)
    c.line(0, h - 116, w - 120, h - 116)
    img("swoosh_tr.png", w - 140, h - 140, 140, 140)
    img("swoosh_bl.png", 0, 0, 120, 152)
    img("fcai_logo.png", w * 0.27 - 40, h - 92, 80, 52)
    img("benha_logo.png", w * 0.62 - 32, h - 92, 64, 52)
    c.setFillColor(colors.HexColor(BLUE))
    c.setFont("Helvetica-Bold", 8)
    c.drawCentredString(w * 0.27, h - 106, "Faculty of Computers & Artificial Intelligence")
    c.drawCentredString(w * 0.62, h - 106, "Benha University")
    c.setLineWidth(3)
    c.line(150, 72, w, 72)
    c.setFillColor(colors.HexColor(NAVY))
    c.setFont("Helvetica", 7)
    c.drawString(165, 60, "Website: http://fci.bu.edu.eg/")
    c.drawRightString(w - 30, 60, "Email: info@fci.bu.edu.eg")
    c.drawString(165, 49, "Address: Banha Mansoura Road, Next to Holding Company for Water Supply & Sanitation, "
                          "Benha, Qalyubia, Egypt")
    c.drawString(165, 39, "Tel: (013) 3188266 - Fax: (013) 3188265")
    c.restoreState()


def export_transcript_pdf(path, student, rows, gpa, credits):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    st = getSampleStyleSheet()
    doc = SimpleDocTemplate(path, pagesize=A4, title="Transcript", topMargin=135, bottomMargin=95,
                            leftMargin=50, rightMargin=50)
    blue = colors.HexColor("#1E5AA8")
    table = Table([TRANSCRIPT_HEADERS] + transcript_table(rows), repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), blue), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F6FB")]),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#C5D3E6")),
        ("FONTSIZE", (0, 0), (-1, -1), 9)]))
    try:
        doc.build([Paragraph("Academic Transcript", st["Title"]),
                   Paragraph(f"<b>{student['name']}</b> &nbsp;|&nbsp; ID {student['id']} &nbsp;|&nbsp; "
                             f"{student['department']} &nbsp;|&nbsp; Year {student['year']}", st["Normal"]),
                   Spacer(1, 12), table, Spacer(1, 12),
                   Paragraph(f"GPA: <b>{gpa:.2f}</b> &nbsp;&nbsp; Credits earned: <b>{credits}</b>", st["Normal"])],
                  onFirstPage=letterhead, onLaterPages=letterhead)
    except OSError as e:
        raise ValidationError(f"Could not write file: {e.strerror}")
