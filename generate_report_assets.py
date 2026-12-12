"""Build reports/REST_API_Report.pdf from the report, docs, results and screenshots.

Needs reportlab:  pip install reportlab
Run from the project root:  python generate_report_assets.py
"""
import re
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.utils import ImageReader
from reportlab.platypus import (Image, KeepTogether, Paragraph, Preformatted,
                                SimpleDocTemplate, Table)

ROOT = Path(__file__).resolve().parent
STYLES = getSampleStyleSheet()
WIDTH = 468  # usable page width in points

# file name -> caption, in the order the assignment lists the test cases
SCREENSHOTS = {
    "01_GET_authorized_200.png": "Successful GET with authentication (200)",
    "03_GET_wrong_credentials_401.png": "Wrong credentials (401)",
    "04_POST_create_transaction_201.png": "Successful POST (201)",
    "06_PUT_update_transaction_200.png": "Successful PUT (200)",
    "07_DELETE_remove_transaction_200.png": "Successful DELETE (200)",
    "08_GET_after_delete_404.png": "Deleted record is gone (404)",
    # added to the report only if these files exist
    "11_dsa_comparison.png": "Search comparison running in the terminal",
    "12_unit_tests.png": "Automated API tests passing",
}
OPTIONAL = {"11_dsa_comparison.png", "12_unit_tests.png"}


def inline(text):
    """Escape a line and convert **bold** and `code` to reportlab markup."""
    text = escape(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    return re.sub(r"`(.+?)`", r'<font face="Courier">\1</font>', text)


def table(rows):
    cells = [[Paragraph(inline(c), STYLES["BodyText"]) for c in row] for row in rows]
    widths = [WIDTH / len(rows[0])] * len(rows[0])
    return Table(cells, colWidths=widths, repeatRows=1, style=[
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ])


def code(text):
    style = STYLES["Code"].clone("small", fontSize=7, leading=9, leftIndent=0)
    return Preformatted(text, style, maxLineLength=105, newLineChars="")


def markdown(text):
    """Convert the small subset of Markdown used in this project."""
    story, rows, block = [], [], None
    for line in text.splitlines() + [""]:
        if block is not None:
            if line.startswith("```"):
                story.append(code("\n".join(block)))
                block = None
            else:
                block.append(line)
            continue
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            if not all(set(c) <= set("-:") for c in cells):
                rows.append(cells)
            continue
        if rows:
            story.append(table(rows))
            rows = []
        if line.startswith("```"):
            block = []
        elif line.startswith("#"):
            level = len(line) - len(line.lstrip("#"))
            style = "Title" if level == 1 else f"Heading{level}"
            story.append(Paragraph(inline(line.lstrip("# ")), STYLES[style]))
        elif line.startswith("- "):
            story.append(Paragraph(inline(line[2:]), STYLES["BodyText"], bulletText="\u2022"))
        elif line.strip():
            story.append(Paragraph(inline(line), STYLES["BodyText"]))
    return story


def screenshots():
    story = []
    for name, caption in SCREENSHOTS.items():
        path = ROOT / "screenshots" / name
        if name in OPTIONAL and not path.exists():
            continue
        width, height = ImageReader(str(path)).getSize()
        story.append(KeepTogether([
            Paragraph(caption, STYLES["Heading3"]),
            Image(str(path), WIDTH, WIDTH * height / width),
        ]))
    return story


def docs():
    text = (ROOT / "docs" / "api_docs.md").read_text(encoding="utf-8")
    text = text.replace("# MoMo REST API Documentation", "## 3. Documentation of endpoints", 1)
    return markdown(re.sub(r"^## (?!3\.)", "### ", text, flags=re.M))


def make_pdf():
    report = (ROOT / "reports" / "report.md").read_text(encoding="utf-8")
    results = (ROOT / "dsa" / "results.txt").read_text(encoding="utf-8")
    includes = {"docs": docs, "results": lambda: [code(results)], "screenshots": screenshots}
    story = []
    # odd items are the names found inside <!-- include: name -->
    for index, part in enumerate(re.split(r"<!-- include: (\w+) -->", report)):
        story += includes[part]() if index % 2 else markdown(part)
    pdf_path = ROOT / "reports" / "REST_API_Report.pdf"
    SimpleDocTemplate(str(pdf_path), leftMargin=72, rightMargin=72,
                      title="Building and Securing a REST API").build(story)
    print(f"Saved {pdf_path}")


if __name__ == "__main__":
    make_pdf()
