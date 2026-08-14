"""
ASR service client helpers.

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

    resp_headers = resp.headers
    print(f"[Status] {resp.status_code}")
    print(f"[Response Headers] {resp_headers}")

    resp_content_type = resp_headers.get("content-type")
    if resp_content_type is not None and "application/json" in resp_content_type:
        content = resp.json()
    else:
        content = resp.text

    print(f"[Response] {content}")
    return content


def get_asr_enable() -> dict:
    url = f"http://{HOST}/asr/service/enable"
    return request_api(url, method="GET")


def set_asr_enable(enable: bool) -> dict:
    url = f"http://{HOST}/asr/service/enable/{enable}"
    return request_api(url, method="POST")


def query_asr_sample(sample_data: list, hotwords: str | list | None = None) -> dict:
    """Send raw audio samples (16 kHz, float in [-1, 1]) directly as JSON."""
    url = f"http://{HOST}/asr/service/query/sample"
    data = {"sample_data": sample_data, "hotwords": hotwords}
    return request_api(url, method="POST", data=data, content_type_is_json=True)


def query_asr_file(file_path: str, hotwords: str | list | None = None) -> dict:
    """Upload an audio file (wav/mp3/etc.), the server decodes it at 16 kHz."""
    url = f"http://{HOST}/asr/service/query/file"
    data = {"hotwords": hotwords if hotwords is not None else ""}
    with open(file_path, "rb") as f:
        files = [("file", (file_path, f, "application/octet-stream"))]
        return request_api(url, method="POST", data=data, files=files, content_type_is_json=False)


def openai_transcriptions(
    file_path: str,
    model: str = "default",
    language: str | None = None,
    prompt: str | None = None,
    temperature: float | None = None,
    response_format: str = "json",
) -> dict:
    """OpenAI-compatible audio transcription endpoint."""
    url = f"http://{HOST}/v1/audio/transcriptions"
    data = {
        "model": model,
        "language": language,
        "prompt": prompt,
        "temperature": temperature,
        "response_format": response_format,
    }
    data = {k: v for k, v in data.items() if v is not None}

    with open(file_path, "rb") as f:
        files = [("file", (file_path, f, "application/octet-stream"))]
        return request_api(url, method="POST", data=data, files=files, content_type_is_json=False)
