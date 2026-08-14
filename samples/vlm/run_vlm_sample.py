"""
VLM (Vision-Language Model) service sample script.

What this script does:
1. Generates a synthetic demo image locally.
2. Checks the VLM service enable state.
3. Queries the VLM with text only.
4. Queries the VLM with text + one image.
5. Prints the streamed answers.

Before running:
- Ensure VLM service is up and the models are prepared.
- Set HOST in vlm_api.py if needed.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

from vlm_api import get_vlm_enable, query_vlm


def generate_demo_images(output_dir: Path) -> list[str]:
    """Generate two simple images the VLM can describe (a blue circle and an
    orange rectangle), used for single-image and image-comparison queries."""
    output_dir.mkdir(parents=True, exist_ok=True)

    specs = [
        ("demo_scene_1.png", "#EAF6FF", "#1E88E5", "#0D47A1", "circle"),
        ("demo_scene_2.png", "#FFF8E1", "#F4511E", "#BF360C", "rectangle"),
    ]

    image_paths: list[str] = []
    for name, bg, fg, outline, shape in specs:
        img = Image.new("RGB", (640, 360), bg)
        draw = ImageDraw.Draw(img)

        if shape == "circle":
            draw.ellipse((200, 80, 440, 320), fill=fg, outline=outline, width=8)
        else:
            draw.rounded_rectangle((160, 100, 480, 300), radius=24, fill=fg, outline=outline, width=8)

        draw.text((20, 20), f"VLM Sample: {name}", fill="#111111")

        file_path = output_dir / name
        img.save(file_path)
        image_paths.append(str(file_path))
        print(f"Generated demo image: {file_path}")

    return image_paths


def run_sample() -> None:
    script_dir = Path(__file__).resolve().parent
    image_dir = script_dir / "sample_images"
    image_files = generate_demo_images(image_dir)
    image_file = image_files[0]

    print("[1/4] check vlm service enabled")
    resp = get_vlm_enable()
    print(resp)
    if resp.get("code") != "ok" or not resp.get("data", {}).get("vlm"):
        raise RuntimeError(f"VLM service is disabled: {resp}")

    try:
        print("[2/4] query vlm by text only")
        last_data, full_message = query_vlm("用一句话介绍什么是视觉语言模型（VLM）。")
        print(f"[Finished] fin={last_data.get('fin') if last_data else None}")
        print(f"[Full message] {full_message}")
        if last_data is None or last_data.get("code") != "ok":
            raise RuntimeError(f"query_vlm(text only) failed: {last_data}")

        print("[3/4] query vlm by text + image")
        last_data, full_message = query_vlm("请描述这张图片里的内容。", image_paths=[image_file])
        print(f"[Finished] fin={last_data.get('fin') if last_data else None}")
        print(f"[Full message] {full_message}")
        if last_data is None or last_data.get("code") != "ok":
            raise RuntimeError(f"query_vlm(text+image) failed: {last_data}")

        print("[4/4] query vlm by text + two images")
        last_data, full_message = query_vlm(
            "比较这两张图片有哪些不同。",
            image_paths=image_files,
        )
        print(f"[Finished] fin={last_data.get('fin') if last_data else None}")
        print(f"[Full message] {full_message}")

        print("Sample finished")
    finally:
        print("No instance to clean up for VLM service")


if __name__ == "__main__":
    run_sample()
