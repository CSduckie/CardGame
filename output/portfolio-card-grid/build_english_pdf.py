"""Typeset source artwork with real, selectable English text into a 17-page PDF."""
from pathlib import Path
from io import BytesIO
from xml.sax.saxutils import escape
import json
import re

from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.lib.utils import ImageReader
from PIL import Image, ImageColor
from pypdf import PdfReader
import pdfplumber

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "output/pdf/Duck_Legion_Cards_and_Tiles_English.pdf"
QA = ROOT / "tmp/pdfs/duck-legion-english"
OUT.parent.mkdir(parents=True, exist_ok=True)
QA.mkdir(parents=True, exist_ok=True)
source = json.loads((HERE / "copy.json").read_text(encoding="utf-8"))
copy = json.loads((HERE / "copy.en.json").read_text(encoding="utf-8"))
pdfmetrics.registerFont(TTFont("Arial", "C:/Windows/Fonts/arial.ttf"))
pdfmetrics.registerFont(TTFont("Arial-Bold", "C:/Windows/Fonts/arialbd.ttf"))
pdfmetrics.registerFontFamily("Arial", normal="Arial", bold="Arial-Bold", italic="Arial", boldItalic="Arial-Bold")
PAPER, INK, MUTED, ACCENT, RULE = "#FBF8F2", "#253444", "#737A7E", "#A16A32", "#DED8CF"
pdf = canvas.Canvas(str(OUT), pagesize=(900, 600), pageCompression=1)
pdf.setTitle("Duck Legion - Card and Tile Mechanics")
pdf.setSubject("English reference: 12 cards, four special tiles and one Boss warning state. Selectable text.")
pdf.setAuthor("Duck Legion")
pdf.setViewerPreference("DisplayDocTitle", "true")
page_width, page_height = 900, 600
layout = []
image_cache = {}

def text(s, x, top, size, color=INK, bold=False, align="left", max_width=None):
    font = "Arial-Bold" if bold else "Arial"
    width = pdfmetrics.stringWidth(s, font, size)
    if max_width is not None and width > max_width:
        raise ValueError(f"Text exceeds its width: {s} ({width} > {max_width})")
    pdf.setFont(font, size)
    pdf.setFillColor(HexColor(color))
    baseline = page_height - top - size * 0.84
    if align == "right":
        pdf.drawRightString(x, baseline, s)
    elif align == "center":
        pdf.drawCentredString(x, baseline, s)
    else:
        pdf.drawString(x, baseline, s)

def line(x1, top, x2):
    pdf.setStrokeColor(HexColor(RULE))
    pdf.setLineWidth(0.7)
    pdf.line(x1, page_height - top, x2, page_height - top)

def paragraph(s, x, top, width, font_size, leading, max_height, center=False):
    style = ParagraphStyle("mechanism", fontName="Arial", fontSize=font_size,
                           leading=leading, textColor=HexColor(INK),
                           alignment=TA_CENTER if center else TA_LEFT,
                           splitLongWords=False, spaceAfter=0)
    p = Paragraph(escape(s), style)
    _, height = p.wrap(width, max_height)
    if height > max_height:
        raise ValueError(f"Paragraph too tall: {height} > {max_height}: {s}")
    p.drawOn(pdf, x, page_height - top - height)
    layout.append({"page": pdf.getPageNumber(), "height": height,
                   "maxHeight": max_height, "text": s})

def artwork(path, x, top, width, height):
    with Image.open(path) as im:
        iw, ih = im.size
    scale = min(width / iw, height / ih)
    dw, dh = iw * scale, ih * scale
    key = (str(path), round(dw), round(dh))
    if key not in image_cache:
        with Image.open(path) as original:
            im = original.convert("RGBA")
            im.thumbnail((round(dw / 72 * 300), round(dh / 72 * 300)), Image.Resampling.LANCZOS)
            background = Image.new("RGBA", im.size, ImageColor.getrgb(PAPER) + (255,))
            background.alpha_composite(im)
            encoded = BytesIO()
            background.convert("RGB").save(encoded, "JPEG", quality=95, subsampling=0, optimize=True)
            encoded.seek(0)
            image_cache[key] = ImageReader(encoded)
    pdf.drawImage(image_cache[key], x + (width - dw) / 2,
                  page_height - top - (height + dh) / 2,
                  width=dw, height=dh, mask="auto")

def begin_page(width, height, name, section):
    global page_width, page_height
    page_width, page_height = width, height
    pdf.setPageSize((width, height))
    pdf.setFillColor(HexColor(PAPER))
    pdf.rect(0, 0, width, height, stroke=0, fill=1)
    key = f"page-{pdf.getPageNumber()}"
    pdf.bookmarkPage(key)
    pdf.addOutlineEntry(f"{section}: {name}", key, level=0)

for original, card in zip(source["cards"], copy["cards"], strict=True):
    assert original["id"] == card["id"]
    begin_page(900, 600, card["name"], "Card")
    text("DUCK LEGION / CARD MECHANICS", 45, 28, 13, MUTED)
    text(f'{card["id"]} / 12', 855, 28, 13, MUTED, align="right")
    line(45, 60, 855)
    artwork(ROOT / "Assets/Art/卡面_改" / original["file"], 40, 85, 305, 450)
    pdf.setStrokeColor(HexColor(RULE))
    pdf.line(370, 80, 370, 505)
    text(card["kind"], 410, 98, 12, ACCENT, max_width=445)
    text(card["name"], 406, 133, 38, bold=True, max_width=449)
    text(card["valueLabel"], 410, 222, 12.5, MUTED, max_width=445)
    text(card["value"], 406, 250, 43, bold=True)
    line(410, 305, 855)
    text(card["heading"], 410, 332, 19, ACCENT, bold=True, max_width=445)
    paragraph(card["body"], 410, 373, 445, 18, 27, 150)
    line(45, 555, 855)
    text("CARD ATLAS", 45, 569, 11.5, MUTED)
    text("DEPLOY / ADVANCE / COMBINE", 855, 569, 11.5, MUTED, align="right")
    pdf.showPage()

for original, grid in zip(source["grids"], copy["grids"], strict=True):
    assert original["id"] == grid["id"]
    begin_page(600, 600, grid["name"], "Tile" if grid["id"] != "05" else "State")
    text(f'DUCK LEGION / {grid["kind"]}', 37.5, 28, 11.5, MUTED, max_width=480)
    text(f'{grid["id"]} / 05', 562.5, 28, 11.5, MUTED, align="right")
    line(37.5, 55, 562.5)
    artwork(ROOT / "Assets/Art/Special Tiles" / original["file"], 155, 77.5, 290, 290)
    text(grid["name"], 300, 383, 30, bold=True, align="center", max_width=500)
    text(grid["heading"], 300, 435, 17, original["accent"], bold=True, align="center", max_width=510)
    paragraph(grid["body"], 45, 475, 510, 15, 21, 70, center=True)
    line(37.5, 555, 562.5)
    text("BATTLEFIELD MECHANICS", 37.5, 569, 11, MUTED)
    text(grid["kind"], 562.5, 569, 11, MUTED, align="right")
    pdf.showPage()
pdf.save()

# Verify actual PDF text objects and complete copy-paste content on every page.
reader = PdfReader(OUT)
assert len(reader.pages) == 17
expected = copy["cards"] + copy["grids"]
normalize = lambda s: re.sub(r"\s+", " ", s).strip()
extracted = []
for index, (page, item) in enumerate(zip(reader.pages, expected, strict=True), 1):
    raw = page.extract_text()
    assert raw and len(raw) > 150, f"Missing text layer on page {index}"
    flat = normalize(raw)
    for field in ("name", "heading", "body"):
        assert normalize(item[field]) in flat, f"Incomplete {field} on page {index}"
    assert not re.search(r"[\u4e00-\u9fff]", raw), f"Untranslated text on page {index}"
    extracted.append(f"PAGE {index}\n{raw}")
with pdfplumber.open(OUT) as doc:
    for index, page in enumerate(doc.pages, 1):
        assert page.chars, f"No native text objects on page {index}"
        for char in page.chars:
            assert char["x0"] >= 0 and char["x1"] <= page.width + 0.1
            assert char["top"] >= 0 and char["bottom"] <= page.height + 0.1
(QA / "text-extraction.txt").write_text("\n\n".join(extracted), encoding="utf-8")
(QA / "layout-check.json").write_text(json.dumps(layout, indent=2), encoding="utf-8")
print(json.dumps({"pdf": str(OUT), "pages": 17,
                  "native_text": True, "all_english_copy_verified": True,
                  "size_mb": round(OUT.stat().st_size / 1024**2, 2)}))
