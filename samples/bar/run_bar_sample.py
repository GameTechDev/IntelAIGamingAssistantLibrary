"""
BAR (Boss Action Recognition) service sample script.

What this script does:
1. Uses the provided frames under `bar/sample_frames` (frame_1.jpg ~ frame_8.jpg).
2. Initializes a BAR instance.
3. Resets the instance (before inserting frames).
4. Inserts one boss action (the frames).
5. Adds two point annotations (100, 160) and (335, 215) to frame 0.
6. Processes and builds the instance.
7. Resets the instance (before querying).
8. Queries with a middle frame and prints the recognized boss action.
9. Cleans up by deleting the instance.

Before running:
- Ensure the frames exist under `bar/sample_frames`.
- Ensure BAR service is up and the models are prepared.
- Set HOST in bar_api.py if needed.
"""

from __future__ import annotations

import re
import time
from pathlib import Path

from bar_api import (
    add_annotation,
    build_bar,
    delete_bar,
    init_bar,
    insert_boss_action,
    list_boss_actions,
    list_bosses,
    process_bar,
    query_boss,
    reset_bar,
)

IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".bmp")

# Two foreground points on frame 0 (label 1) that mark the target region.
ANNOTATION_POINTS = [[100, 160], [335, 215]]
ANNOTATION_LABELS = [1, 1]


def _natural_key(path: Path):
    """Sort key that orders frame_2 before frame_10."""
    return [int(part) if part.isdigit() else part for part in re.split(r"(\d+)", path.stem)]


def collect_frames(frame_dir: Path) -> list[str]:
    """Collect the provided sample frames, sorted by filename."""
    if not frame_dir.exists():
        raise FileNotFoundError(
            f"Frame directory not found: {frame_dir}\n"
            "Please place the sample frames under bar/sample_frames."
        )

    frames = []
    for ext in IMAGE_EXTENSIONS:
        frames.extend(frame_dir.glob(f"*{ext}"))

    if not frames:
        raise FileNotFoundError(f"No image files found under {frame_dir}")

    frames = sorted(frames, key=_natural_key)
    print(f"Using {len(frames)} provided frames under {frame_dir}")
    for f in frames:
        print(f"  - {f.name}")

    return [str(f) for f in frames]


def run_sample() -> None:
    timestamp = int(time.time())
    instance_id = f"sample_bar_{timestamp}"
    boss_id = "sample_boss"
    action_id = "sample_action"

    script_dir = Path(__file__).resolve().parent
    frame_dir = script_dir / "sample_frames"
    frames = collect_frames(frame_dir)

    if len(frames) < 2:
        raise RuntimeError(f"At least 2 frames are required, got {len(frames)}.")

    print("[1/11] init instance")
    resp = init_bar(instance_id)
    print(resp)
    if resp.get("code") != "ok":
        raise RuntimeError(f"init_bar failed: {resp}")

    try:
        print("[2/11] reset instance (required before inserting frames)")
        resp = reset_bar(instance_id, reset_database=False)
        print(resp)
        if resp.get("code") != "ok":
            raise RuntimeError(f"reset_bar failed: {resp}")

        print("[3/11] insert boss action")
        resp = insert_boss_action(instance_id, boss_id, action_id, frames, is_background_action=False)
        print(resp)
        if resp.get("code") != "ok":
            raise RuntimeError(f"insert_boss_action failed: {resp}")

        print("[4/11] list bosses")
        resp = list_bosses(instance_id)
        print(resp)
        if resp.get("code") != "ok":
            raise RuntimeError(f"list_bosses failed: {resp}")
        boss_ids = resp.get("data", {}).get("boss_ids", [])
        if boss_id not in boss_ids:
            raise RuntimeError(f"boss {boss_id} not found in {boss_ids}")

        print("[5/11] list boss actions")
        resp = list_boss_actions(instance_id, boss_id)
        print(resp)
        if resp.get("code") != "ok":
            raise RuntimeError(f"list_boss_actions failed: {resp}")

        print("[6/11] add annotation to frame 0")
        # Two foreground points (100, 160) and (335, 215) on frame 0.
        resp = add_annotation(
            instance_id,
            boss_id,
            frame_index=0,
            points=ANNOTATION_POINTS,
            labels=ANNOTATION_LABELS,
        )
        if isinstance(resp, bytes):
            print(f"annotation mask returned: {len(resp)} bytes")
        else:
            print(resp)
            raise RuntimeError(f"add_annotation failed: {resp}")

        print("[7/11] process instance")
        resp = process_bar(instance_id)
        print(resp)
        if resp.get("code") != "ok":
            raise RuntimeError(f"process_bar failed: {resp}")

        print("[8/11] build instance")
        resp = build_bar(instance_id)
        print(resp)
        if resp.get("code") != "ok":
            raise RuntimeError(f"build_bar failed: {resp}")

        print("[9/11] reset instance (required before query)")
        resp = reset_bar(instance_id, reset_database=False)
        print(resp)
        if resp.get("code") != "ok":
            raise RuntimeError(f"reset_bar failed: {resp}")

        print("[10/11] query boss with a frame from the sequence")
        query_frame = frames[len(frames) // 2]
        resp = query_boss(instance_id, boss_id, query_frame, k_actions=3)
        print(resp)
        if resp.get("code") != "ok":
            raise RuntimeError(f"query_boss failed: {resp}")

        data = resp.get("data", {})
        results = data.get("results", [])
        print(f"query results: {results}")
        if results:
            top = results[0]
            print(f"top1 => boss_id={top.get('boss_id')}, action_id={top.get('action_id')}, score={top.get('score')}")
        else:
            print("no recognition results returned (expectation depends on the model/frames)")

        print("[11/11] query boss without a filter (all bosses)")
        resp = query_boss(instance_id, "", query_frame, k_actions=3)
        print(resp)

        print("Sample finished")
    finally:
        print("Cleanup: delete instance")
        cleanup_resp = delete_bar(instance_id)
        print(cleanup_resp)


if __name__ == "__main__":
    run_sample()
