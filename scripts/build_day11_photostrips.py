"""Build the two A4 photobooth strips used by Advent day 11."""

from io import BytesIO
from pathlib import Path

from PIL import Image, ImageEnhance, ImageOps
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "print" / "tiras-dia-11-a4.pdf"
MM = 72 / 25.4

STRIPS = [
    [
        ("assets/memories/moment-02.png", (0.55, 0.49)),
        ("assets/memories/moment-03.png", (0.51, 0.48)),
        ("assets/print/juntos-en-el-estadio.jpg", (0.51, 0.59)),
        ("assets/memories/moment-09.png", (0.53, 0.55)),
    ],
    [
        ("assets/memories/moment-04.png", (0.52, 0.53)),
        ("assets/memories/moment-20.jpg", (0.48, 0.53)),
        ("assets/print/juntos-en-la-mesa.jpg", (0.52, 0.57)),
        ("assets/memories/moment-18.png", (0.58, 0.50)),
    ],
]


def make_frame(path: Path, focus: tuple[float, float]) -> ImageReader:
    with Image.open(path) as source:
        image = ImageOps.exif_transpose(source).convert("RGB")
        width, height = image.size
        ratio = 54 / 43
        if width / height > ratio:
            crop_w, crop_h = int(height * ratio), height
        else:
            crop_w, crop_h = width, int(width / ratio)
        left = max(0, min(width - crop_w, round(focus[0] * width - crop_w / 2)))
        top = max(0, min(height - crop_h, round(focus[1] * height - crop_h / 2)))
        image = image.crop((left, top, left + crop_w, top + crop_h))
        image = image.resize((1276, 1016), Image.Resampling.LANCZOS)
        image = ImageOps.autocontrast(ImageOps.grayscale(image), cutoff=1)
        image = ImageEnhance.Brightness(image).enhance(1.08)
        image = ImageOps.colorize(image, black="#272b32", white="#fffaf2")
        data = BytesIO()
        image.save(data, format="JPEG", quality=89, optimize=True)
        data.seek(0)
        return ImageReader(data)


def draw_heart(pdf: canvas.Canvas, cx: float, cy: float, size: float) -> None:
    p = pdf.beginPath()
    p.moveTo(cx, cy - size * 0.45)
    p.curveTo(cx - size * 1.1, cy + size * 0.25, cx - size * 0.55, cy + size, cx, cy + size * 0.45)
    p.curveTo(cx + size * 0.55, cy + size, cx + size * 1.1, cy + size * 0.25, cx, cy - size * 0.45)
    pdf.drawPath(p, fill=1, stroke=0)


def build() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    pdf = canvas.Canvas(str(OUT), pagesize=A4, pageCompression=1)
    pdf.setTitle("Dos tiras de nuestros recuerdos - Día 11")
    page_w, page_h = A4

    pdf.setFillColor(colors.HexColor("#fffdf9"))
    pdf.rect(0, 0, page_w, page_h, fill=1, stroke=0)
    pdf.setFillColor(colors.HexColor("#694650"))
    pdf.setFont("Helvetica-Bold", 15)
    pdf.drawCentredString(page_w / 2, page_h - 19 * MM, "NUESTROS RECUERDOS")
    pdf.setFont("Helvetica", 9)
    pdf.setFillColor(colors.HexColor("#94777b"))
    pdf.drawCentredString(page_w / 2, page_h - 25 * MM, "Dos tiras para guardar juntitos")

    strip_w, strip_h = 62 * MM, 220 * MM
    gap = 20 * MM
    left_x = (page_w - (strip_w * 2 + gap)) / 2
    strip_y = 39 * MM
    frame_w, frame_h = 54 * MM, 43 * MM
    frame_gap = 2.5 * MM

    for number, photos in enumerate(STRIPS):
        x = left_x + number * (strip_w + gap)
        pdf.setStrokeColor(colors.HexColor("#bdadb0"))
        pdf.setDash(2.2, 3.2)
        pdf.setLineWidth(0.55)
        pdf.roundRect(x - 2.5 * MM, strip_y - 2.5 * MM, strip_w + 5 * MM, strip_h + 5 * MM, 4 * MM, fill=0, stroke=1)
        pdf.setDash()
        pdf.setFillColor(colors.HexColor("#ffffff"))
        pdf.setStrokeColor(colors.HexColor("#eadfe0"))
        pdf.roundRect(x, strip_y, strip_w, strip_h, 2.2 * MM, fill=1, stroke=1)

        for index, (relative, focus) in enumerate(photos):
            frame_x = x + 4 * MM
            frame_y = strip_y + strip_h - 9 * MM - frame_h - index * (frame_h + frame_gap)
            pdf.drawImage(make_frame(ROOT / relative, focus), frame_x, frame_y, frame_w, frame_h, mask="auto")

        footer_y = strip_y + 11 * MM
        pdf.setStrokeColor(colors.HexColor("#d7c8c7"))
        pdf.line(x + 11 * MM, footer_y + 10 * MM, x + 51 * MM, footer_y + 10 * MM)
        pdf.setFillColor(colors.HexColor("#bf6a7c"))
        draw_heart(pdf, x + strip_w / 2, footer_y + 6.7 * MM, 2.8 * MM)
        pdf.setFillColor(colors.HexColor("#60484e"))
        pdf.setFont("Helvetica-Bold", 9)
        pdf.drawCentredString(x + strip_w / 2, footer_y, "HARUMY + TU ESPOSHITO")
        pdf.setFont("Helvetica", 6.5)
        pdf.setFillColor(colors.HexColor("#a58a8d"))
        pdf.drawCentredString(x + strip_w / 2, footer_y - 4 * MM, "NUESTROS MOMENTOS")

    pdf.setFont("Helvetica", 7.5)
    pdf.setFillColor(colors.HexColor("#9a8589"))
    pdf.drawCentredString(page_w / 2, 19 * MM, "Imprimir en A4 al 100% de escala y recortar por la línea punteada")
    pdf.save()
    print(OUT)


if __name__ == "__main__":
    build()
