"""
BAR (Boss Action Recognition) service client helpers.

All functions call the local GameAssistantToolServer HTTP API. Set HOST if your
server is deployed elsewhere.
"""

import json

import requests

HOST = "127.0.0.1:9190"
TIMEOUT = 120


def request_api(
    url: str,
    method: str = "post",
    data: dict | None = None,
    files: list | None = None,
    content_type_is_json: bool = True,
) -> dict | bytes:
    """POST/GET helper. Returns parsed dict for JSON responses, raw bytes
    otherwise (e.g. mask image responses from annotation/track endpoints)."""
    method = method.upper()
    print(f"[URL] {url}")
    print(f"[Method] {method}")
    if data is not None:
        print(f"[Data] {data}")
    if files is not None:
        print(f"[Files] {files}")

    resp = None
    if method == "GET":
        resp = requests.get(url, timeout=TIMEOUT)
    else:
        request_data = data
        if content_type_is_json and data is not None:
            request_data = json.dumps(data, ensure_ascii=False)
        resp = requests.post(url, data=request_data, files=files, timeout=TIMEOUT)

    print(f"[Status] {resp.status_code}")

    resp_content_type = resp.headers.get("content-type")
    if resp_content_type is not None and "application/json" in resp_content_type:
        content = resp.json()
        print(f"[Response] {content}")
        return content

    content = resp.content
    print(f"[Response] {len(content)} bytes")
    return content


#>> Service management

def bar_service_enable(enable: bool | None = None) -> dict:
    """Pass enable=None to only query the current enable state."""
    url = f"http://{HOST}/bar/service/enable"
    data = {"enable": enable}
    return request_api(url, method="POST", data=data, content_type_is_json=True)


def bar_service_list() -> dict:
    url = f"http://{HOST}/bar/service/list"
    return request_api(url, method="GET")


def init_bar(instance_id: str) -> dict:
    url = f"http://{HOST}/bar/service/init"
    data = {"instance_id": instance_id}
    return request_api(url, method="POST", data=data, content_type_is_json=True)


def delete_bar(instance_id: str) -> dict:
    url = f"http://{HOST}/bar/service/delete"
    data = {"instance_id": instance_id}
    return request_api(url, method="POST", data=data, content_type_is_json=True)


#>> Boss & action

def list_bosses(instance_id: str) -> dict:
    url = f"http://{HOST}/bar/boss/list"
    data = {"instance_id": instance_id}
    return request_api(url, method="POST", data=data, content_type_is_json=True)


def list_boss_actions(instance_id: str, boss_id: str) -> dict:
    url = f"http://{HOST}/bar/boss/action/list"
    data = {"instance_id": instance_id, "boss_id": boss_id}
    return request_api(url, method="POST", data=data, content_type_is_json=True)


def insert_boss_action(
    instance_id: str,
    boss_id: str,
    action_id: str,
    frame_paths: list[str],
    is_background_action: bool = False,
) -> dict:
    """Upload the frames of one boss action as a multipart request."""
    url = f"http://{HOST}/bar/boss/action/insert"
    data = {
        "instance_id": instance_id,
        "boss_id": boss_id,
        "action_id": action_id,
        "is_background_action": "true" if is_background_action else "false",
    }
    files = [("frames", open(frame, "rb")) for frame in frame_paths]
    try:
        return request_api(url, method="POST", data=data, files=files, content_type_is_json=False)
    finally:
        for f in files:
            f[1].close()


#>> Annotation & build

def add_annotation(
    instance_id: str,
    boss_id: str,
    frame_index: int,
    points: list[list[int]],
    labels: list[int],
    box: list[list[int]] | None = None,
) -> dict | bytes:
    """Add SAM-style point/box prompts to a frame. Returns the mask image bytes
    on success, or a dict (fail) otherwise."""
    url = f"http://{HOST}/bar/annotation/add"
    data = {
        "instance_id": instance_id,
        "boss_id": boss_id,
        "frame_index": frame_index,
        "points": points,
        "labels": labels,
    }
    if box is not None:
        data["box"] = box
    return request_api(url, method="POST", data=data, content_type_is_json=True)


def process_bar(instance_id: str) -> dict:
    url = f"http://{HOST}/bar/service/process"
    data = {"instance_id": instance_id}
    return request_api(url, method="POST", data=data, content_type_is_json=True)


def build_bar(instance_id: str) -> dict:
    url = f"http://{HOST}/bar/service/build"
    data = {"instance_id": instance_id}
    return request_api(url, method="POST", data=data, content_type_is_json=True)


def reset_bar(instance_id: str, reset_database: bool = False) -> dict:
    """Reset the recognizer/builder state. Call this before querying so the
    recognizer reloads the database built by build_bar."""
    url = f"http://{HOST}/bar/service/reset"
    data = {"instance_id": instance_id, "reset_database": reset_database}
    return request_api(url, method="POST", data=data, content_type_is_json=True)


#>> Recognition

def query_boss(instance_id: str, boss_id: str, frame_path: str, k_actions: int = 3) -> dict:
    """Recognize the boss action from one frame. boss_id may be a single id or
    a list of ids (pass them as JSON string for a list)."""
    url = f"http://{HOST}/bar/boss/query"
    data = {
        "instance_id": instance_id,
        "boss_id": boss_id,
        "k_actions": k_actions,
    }
    with open(frame_path, "rb") as f:
        files = [("frame", (frame_path, f, "image/png"))]
        return request_api(url, method="POST", data=data, files=files, content_type_is_json=False)
