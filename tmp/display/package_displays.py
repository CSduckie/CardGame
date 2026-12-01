"""Validate and package the eight selected, unmodified game screenshots.

Run --validate-available while captures are still in progress. Run without
arguments once all eight files exist to copy, create the overview, and zip.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[2]
SOURCE_DIR = ROOT / "output" / "display"
OUTPUT_DIR = ROOT / "output" / "game-display"
IMAGE_DIR = OUTPUT_DIR / "4K"
OVERVIEW_PATH = OUTPUT_DIR / "Display_Overview.jpg"
ZIP_PATH = OUTPUT_DIR / "Duck_Legion_8_Displays_4K.zip"
EXPECTED_SIZE = (3840, 2160)

SELECTION = (
    ("01_Battle_Deployment_4K.png", "01_Battle_Deployment.png", "01  Battle Deployment"),
    ("02_Battle_Card_Combination_4K-1.png", "02_Battle_Combination.png", "02  Card Combination"),
    ("03_Battle_Elite_Thief_4K.png", "03_Elite_Thief.png", "03  Elite Thief"),
    ("04_Battle_Boss_Warning_4K.png", "04_Boss_Warning.png", "04  Boss Warning"),
    ("01_Map_Route_4K.png", "05_Map_Route.png", "05  Map Route"),
    ("06_Card_Reward_4K.png", "06_Card_Reward.png", "06  Card Reward"),
    ("07_Inventory_Overview_4K-1.png", "07_Inventory_Overview.png", "07  Inventory Overview"),
    ("08_Inventory_Detail_4K-1.png", "08_Inventory_Detail.png", "08  Inventory Detail"),
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def validate_image(path: Path) -> dict:
    size_bytes = path.stat().st_size
    if size_bytes <= 0:
        raise ValueError(f"Empty screenshot: {path}")
    with Image.open(path) as image:
        if image.format != "PNG":
            raise ValueError(f"Expected PNG, found {image.format}: {path}")
        image.verify()
    with Image.open(path) as image:
        if image.size != EXPECTED_SIZE:
            raise ValueError(f"Expected {EXPECTED_SIZE}, found {image.size}: {path}")
        if "A" in image.getbands() and image.getchannel("A").getextrema()[1] == 0:
            raise ValueError(f"Fully transparent screenshot: {path}")
        with image.convert("RGB") as rgb:
            extrema = rgb.getextrema()
        if not any(low != high for low, high in extrema):
            raise ValueError(f"Single-color screenshot: {path}")
    return {
        "file": path.name,
        "bytes": size_bytes,
        "dimensions": list(EXPECTED_SIZE),
        "non_monochrome": True,
        "sha256": sha256_file(path),
    }


def label_font() -> ImageFont.ImageFont:
    for candidate in (
        Path("C:/Windows/Fonts/segoeui.ttf"),
        Path("C:/Windows/Fonts/arial.ttf"),
    ):
        if candidate.is_file():
            return ImageFont.truetype(str(candidate), 18)
    return ImageFont.load_default(size=18)


def create_overview() -> None:
    thumb_width, thumb_height = 640, 360
    label_height = 34
    outer_margin, gutter = 24, 20
    cell_height = thumb_height + label_height
    width = 2 * outer_margin + 2 * thumb_width + gutter
    height = 2 * outer_margin + 4 * cell_height + 3 * gutter
    sheet = Image.new("RGB", (width, height), "#F4F3EF")
    draw = ImageDraw.Draw(sheet)
    font = label_font()
    for index, (_, output_name, label) in enumerate(SELECTION):
        row, column = divmod(index, 2)
        x = outer_margin + column * (thumb_width + gutter)
        y = outer_margin + row * (cell_height + gutter)
        with Image.open(IMAGE_DIR / output_name) as source:
            with source.convert("RGB") as rgb:
                thumb = rgb.resize((thumb_width, thumb_height), Image.Resampling.LANCZOS)
            sheet.paste(thumb, (x, y))
            thumb.close()
        draw.rectangle(
            (x, y + thumb_height, x + thumb_width - 1, y + cell_height - 1),
            fill="#FFFFFF",
        )
        bounds = draw.textbbox((0, 0), label, font=font)
        text_height = bounds[3] - bounds[1]
        text_y = y + thumb_height + (label_height - text_height) / 2 - bounds[1]
        draw.text((x + 12, text_y), label, font=font, fill="#333333")
    sheet.save(OVERVIEW_PATH, format="JPEG", quality=94, subsampling=0)
    sheet.close()


def package(audits: dict[str, dict]) -> dict:
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    for source_name, output_name, _ in SELECTION:
        target = IMAGE_DIR / output_name
        shutil.copy2(SOURCE_DIR / source_name, target)
        if sha256_file(target) != audits[source_name]["sha256"]:
            raise ValueError(f"Copy hash mismatch: {target}")

    create_overview()
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for _, output_name, _ in SELECTION:
            archive.write(IMAGE_DIR / output_name, arcname=output_name)

    expected_names = [item[1] for item in SELECTION]
    with zipfile.ZipFile(ZIP_PATH) as archive:
        if archive.namelist() != expected_names:
            raise ValueError("ZIP contents do not match the eight selected screenshots")
        if (bad_file := archive.testzip()) is not None:
            raise ValueError(f"ZIP CRC validation failed: {bad_file}")
        for source_name, output_name, _ in SELECTION:
            digest = hashlib.sha256(archive.read(output_name)).hexdigest()
            if digest != audits[source_name]["sha256"]:
                raise ValueError(f"ZIP hash mismatch: {output_name}")

    return {
        "status": "packaged",
        "count": len(SELECTION),
        "image_directory": str(IMAGE_DIR),
        "overview": str(OVERVIEW_PATH),
        "overview_dimensions": [1348, 1684],
        "zip": str(ZIP_PATH),
        "zip_entries": expected_names,
        "all_copy_and_zip_hashes_match": True,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--validate-available",
        action="store_true",
        help="Validate existing selections only; allow missing captures and create no outputs.",
    )
    args = parser.parse_args()
    audits = {}
    missing = []
    for source_name, _, _ in SELECTION:
        source = SOURCE_DIR / source_name
        if not source.is_file():
            missing.append(source_name)
            continue
        audits[source_name] = validate_image(source)
    print(json.dumps({"validated": list(audits.values()), "missing": missing}, indent=2))
    if args.validate_available:
        return 0
    if missing:
        print("Packaging deferred: all eight source screenshots must exist.", file=sys.stderr)
        return 2
    print(json.dumps(package(audits), indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        raise SystemExit(1)
