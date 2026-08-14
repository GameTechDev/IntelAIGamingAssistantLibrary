"""
OCR service client helpers.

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


def get_ocr_enable() -> dict:
    url = f"http://{HOST}/ocr/service/enable"
    return request_api(url, method="GET")


def set_ocr_enable(enable: bool) -> dict:
    url = f"http://{HOST}/ocr/service/enable/{enable}"
    return request_api(url, method="POST")


def query_ocr_file(file_path: str, return_boxes: bool = False) -> dict:
    """Upload an image and get recognized text. When return_boxes is True the
    response also contains per-line bounding boxes."""
    url = f"http://{HOST}/ocr/service/query/file"
    data = {"return_boxes": return_boxes}
    with open(file_path, "rb") as f:
        files = [("file", (file_path, f, "image/png"))]
        return request_api(url, method="POST", data=data, files=files, content_type_is_json=False)
