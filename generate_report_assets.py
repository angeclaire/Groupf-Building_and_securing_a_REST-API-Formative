from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer


ROOT = Path(__file__).resolve().parent


def make_screenshots():
    screenshot_dir = ROOT / "screenshots"
    font_paths = [
        r"C:\Windows\Fonts\consola.ttf",
        r"C:\Windows\Fonts\cour.ttf",
        r"C:\Windows\Fonts\lucon.ttf",
    ]
    font_path = next((p for p in font_paths if Path(p).exists()), None)
    font = ImageFont.truetype(font_path, 18) if font_path else ImageFont.load_default()
    for text_file in sorted(screenshot_dir.glob("*.txt")):
        text = text_file.read_text(encoding="utf-8")
        margin = 30
        lines = text.splitlines() or [""]
        line_height = 24
        width = 1280
        height = max(240, margin * 2 + line_height * len(lines) + 80)
        image = Image.new("RGB", (width, height), "white")
        draw = ImageDraw.Draw(image)
        y = margin
        for line in lines:
            while len(line) > 130:
                draw.text((margin, y), line[:130], fill="black", font=font)
                y += line_height
                line = line[130:]
            draw.text((margin, y), line, fill="black", font=font)
            y += line_height
        image.save(screenshot_dir / (text_file.stem + ".png"))


def make_pdf():
    report_path = ROOT / "reports" / "report.md"
    pdf_path = ROOT / "reports" / "REST_API_Report.pdf"
    styles = getSampleStyleSheet()
    story = []
    for line in report_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("# "):
            story.append(Paragraph(line[2:], styles["Title"]))
            story.append(Spacer(1, 12))
        elif line.startswith("## "):
            story.append(Spacer(1, 10))
            story.append(Paragraph(line[3:], styles["Heading2"]))
        else:
            story.append(Paragraph(line, styles["BodyText"]))
            story.append(Spacer(1, 6))
    SimpleDocTemplate(str(pdf_path)).build(story)


if __name__ == "__main__":
    make_screenshots()
    make_pdf()
    print("Generated screenshots and reports/REST_API_Report.pdf")
