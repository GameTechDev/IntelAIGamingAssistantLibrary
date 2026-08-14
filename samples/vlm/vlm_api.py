"""
VLM (Vision-Language Model) service client helpers.

All functions call the local GameAssistantToolServer HTTP API. Set HOST if your
server is deployed elsewhere.
"""

import json
from typing import Callable

import requests

HOST = "127.0.0.1:9190"
TIMEOUT = 120


def request_api(
    url: str,
    method: str = "post",
    data: dict | None = None,
    files: list | None = None,
    content_type_is_json: bool = True,
) -> dict:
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
    print(f"[Response] {resp.json()}")
    return resp.json()


def get_vlm_enable() -> dict:
    url = f"http://{HOST}/vlm/service/enable"
    return request_api(url, method="GET")


def set_vlm_enable(enable: bool) -> dict:
    url = f"http://{HOST}/vlm/service/enable/{enable}"
    return request_api(url, method="POST")


def query_vlm(
    text: str,
    image_paths: list[str] | None = None,
    on_event: Callable | None = None,
) -> tuple[dict, str]:
    """Query the VLM with text and optional images. The endpoint streams the
    answer via SSE. Returns (last_event_data, full_message)."""
    url = f"http://{HOST}/vlm/service/query"
    data = {"text": text}

    files = None
    if image_paths is not None and len(image_paths) > 0:
        files = [("images", open(image_path, "rb")) for image_path in image_paths]

    try:
        resp = requests.post(url, data=data, files=files, stream=True, timeout=TIMEOUT)

        resp_content_type = resp.headers.get("content-type", "")
        print(f"[Status] {resp.status_code}")
        print(f"[Response Headers] {resp.headers}")

        if "text/event-stream" not in resp_content_type:
            try:
                content = resp.json()
            except Exception:
                content = {"code": "fail", "msg": resp.text}
            print(f"[Response] {content}")
            return content, ""

        # Parse the SSE stream. Each event carries one chunk of the message.
        buffer = ""
        full_message = ""
        last_data = None

        for chunk in resp.iter_content(chunk_size=1024):
            buffer += chunk.decode("utf-8")
            while "\n" in buffer:
                line, buffer = buffer.split("\n", 1)
                line = line.strip()
                if not line.startswith("data:"):
                    continue

                payload = line[len("data:"):].strip()
                if not payload:
                    continue

                event = json.loads(payload)
                last_data = event
                print(f"[Event] {event}")

                if on_event is not None:
                    on_event(event)

                message = event.get("data", {}).get("message") or ""
                if message:
                    full_message += message

                if event.get("fin"):
                    buffer = ""
                    break

            if last_data is not None and last_data.get("fin"):
                break

        return last_data, full_message
    finally:
        if files is not None:
            for f in files:
                f[1].close()
