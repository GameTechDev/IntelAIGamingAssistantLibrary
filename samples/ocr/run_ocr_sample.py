"""
OCR service sample script.

What this script does:
1. Generates a synthetic demo image with text lines locally.
2. Checks the OCR service enable state.
3. Queries OCR with the image and prints the recognized text.
4. Queries again with return_boxes=True to show per-line bounding boxes.

Before running:
- Ensure OCR service is up and the models are prepared.
- Set HOST in ocr_api.py if needed.
"""

from __future__ import annotations

import os
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from ocr_api import get_ocr_enable, query_ocr_file


def find_font(size: int) -> ImageFont.FreeTypeFont | None:
    """Try to load a readable truetype font; return None if unavailable."""
    candidates = [
        "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/simhei.ttf",
        "C:/Windows/Fonts/simsun.ttc",
        "C:/Windows/Fonts/arial.ttf",
        "/System/Library/Fonts/PingFang.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    return None


def generate_demo_image(output_dir: Path) -> str:
    """Generate an image containing several text lines for OCR recognition."""
    output_dir.mkdir(parents=True, exist_ok=True)
    file_path = output_dir / "demo_text.png"

    text_lines = [
        "Hello OCR 123456",
        "GameAssistantToolServer",
        "文字识别示例",
        "OCR Recognition Demo",
    ]

    font = find_font(56)

    # Without a truetype font we fall back to the tiny default bitmap font and
    # upscale the whole image with nearest-neighbor sampling to enlarge it.
    if font is None:
        width, height = 640, 200
        img = Image.new("RGB", (width, height), "white")
        draw = ImageDraw.Draw(img)
        default_font = ImageFont.load_default()
        y = 20
        for line in text_lines:
            draw.text((20, y), line, fill="black", font=default_font)
            y += 28
        scale = 4
        img = img.resize((width * scale, height * scale), Image.NEAREST)
    else:
        width, height = 1000, 400
        img = Image.new("RGB", (width, height), "white")
        draw = ImageDraw.Draw(img)
        y = 60
        for line in text_lines:
            draw.text((60, y), line, fill="black", font=font)
            y += 110

    img.save(file_path)
    print(f"Generated demo image: {file_path}")
    return str(file_path)


def run_sample() -> None:
    script_dir = Path(__file__).resolve().parent
    image_dir = script_dir / "sample_images"
    image_file = generate_demo_image(image_dir)

    print("[1/4] check ocr service enabled")
    resp = get_ocr_enable()
    print(resp)
    if resp.get("code") != "ok" or not resp.get("data", {}).get("ocr"):
        raise RuntimeError(f"OCR service is disabled: {resp}")

    try:
        print("[2/4] query ocr (text only)")
        resp = query_ocr_file(image_file, return_boxes=False)
        print(resp)
        if resp.get("code") != "ok":
            raise RuntimeError(f"query_ocr_file failed: {resp}")
        output = resp.get("data", {}).get("output")
        print(f"recognized text:\n{output}")

        print("[3/4] query ocr (with boxes)")
        resp = query_ocr_file(image_file, return_boxes=True)
        print(resp)
        if resp.get("code") != "ok":
            raise RuntimeError(f"query_ocr_file(return_boxes=True) failed: {resp}")
        data = resp.get("data", {})
        boxes = data.get("boxes")
        print(f"recognized text:\n{data.get('output')}")
        if boxes is not None:
            print(f"num boxes: {len(boxes)}")
            print(f"boxes: {boxes}")

        print("[4/4] query ocr on an image without text")
        blank_file = image_dir / "blank.png"
        Image.new("RGB", (400, 200), "white").save(blank_file)
        resp = query_ocr_file(str(blank_file), return_boxes=True)
        print(resp)
        if resp.get("code") != "ok":
            raise RuntimeError(f"query_ocr_file(blank) failed: {resp}")

        print("Sample finished")
    finally:
        print("No instance to clean up for OCR service")


if __name__ == "__main__":
    run_sample()
