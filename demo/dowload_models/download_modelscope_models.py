from __future__ import annotations

import argparse
import multiprocessing as mp
import os
import shutil
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from queue import Empty

try:
    import msvcrt
except ImportError:  # 非 Windows
    msvcrt = None

try:
    from modelscope.hub.snapshot_download import snapshot_download
except Exception:
    snapshot_download = None


# ---------------------------------------------------------------------------
# 模型清单：repo_id、目标目录、分组、大小
# 大小为 ../GameAssistantToolServer/models 目录中对应模型的已安装大小。
# ---------------------------------------------------------------------------
MODEL_ENTRIES: list[dict] = [
    {
        "repo_id": "DeviLeo/Qwen3-4B-int4-ov",
        "dest": ("models", "llm"),
        "group": {"zh": "大语言模型", "en": "LLM"},
        "size": "2.1 GB",
        "size_bytes": 2290596029,
    },
    {
        "repo_id": "DeviLeo/bge-m3-int4-sym-ov",
        "dest": ("models", "emb"),
        "group": {"zh": "文本向量模型", "en": "Embedding"},
        "size": "436 MB",
        "size_bytes": 457203692,
    },
    {
        "repo_id": "DeviLeo/bge-reranker-v2-m3-int4-sym-ov",
        "dest": ("models", "rerank"),
        "group": {"zh": "重排序模型", "en": "Rerank"},
        "size": "435 MB",
        "size_bytes": 455739321,
    },
    {
        "repo_id": "DeviLeo/gme-Qwen2-VL-2B-Instruct-int4-sym-ov",
        "dest": ("models", "mmr", "gme"),
        "group": {"zh": "多模态向量模型", "en": "MMR"},
        "size": "1.4 GB",
        "size_bytes": 1479390467,
    },
    {
        "repo_id": "DeviLeo/FunASR-ov",
        "dest": ("models", "asr"),
        "group": {"zh": "语音识别模型", "en": "ASR"},
        "size": "401 MB",
        "size_bytes": 420135243,
    },
    {
        "repo_id": "DeviLeo/PaddleOCR-ov",
        "dest": ("models", "ocr"),
        "group": {"zh": "文字识别模型", "en": "OCR"},
        "size": "8.4 MB",
        "size_bytes": 8797252,
    },
    {
        "repo_id": "DeviLeo/BossActionRecognition",
        "dest": ("models", "bar"),
        "group": {"zh": "Boss招式识别模型", "en": "Action"},
        "size": "31 MB",
        "size_bytes": 32653711,
    },
    {
        "repo_id": "DeviLeo/Qwen3.5-4B-int4-ov",
        "dest": ("models", "vlm"),
        "group": {"zh": "视觉语言模型", "en": "VLM"},
        "size": "3.3 GB",
        "size_bytes": 3113464525,
    },
    {
        "repo_id": "DeviLeo/zh_core_web_sm-3.8.0",
        "dest": ("models", "splitter"),
        "group": {"zh": "文本分块模型", "en": "Splitter"},
        "size": "75 MB",
        "size_bytes": 78779428,
        "splitter": "zh",
    },
    {
        "repo_id": "DeviLeo/en_core_web_sm-3.8.0",
        "dest": ("models", "splitter"),
        "group": {"zh": "文本分块模型", "en": "Splitter"},
        "size": "75 MB",
        "size_bytes": 78779428,
        "splitter": "en",
    },
]


MESSAGES = {
    "zh": {
        "script_description": "从 ModelScope 下载 DeviLeo 模型并放置到 models\\ 目录。",
        "root_help": "项目根目录。models\\ 会创建在该目录下。默认：当前目录。",
        "splitter_help": "预选分词模型（zh 或 en）作为默认选择。",
        "missing_sdk": "未找到 modelscope SDK，请先安装: pip install modelscope",
        "root_prompt": "请输入游戏助手服务端目录路径（留空则默认下载到当前目录的 ./models）",
        "root_invalid": "路径无效：它已存在但不是目录，请重新输入。",
        "model_list_title": "可用模型列表（输入编号选择要下载的项）:",
        "checkbox_title": "可用模型列表",
        "size_label": "大小",
        "dest_label": "目标目录",
        "checkbox_hint": "↑/↓ 移动   空格 勾选/取消   a 全选/全不选   回车 确认   q/0 取消",
        "footer_summary": "已选 {count} 个 · 预计下载 {size}",
        "checked_count": "已勾选 {count} 个模型：",
        "select_prompt": "请输入要下载的模型编号（支持 1,3-5；all=全部，0=取消）: ",
        "default_prefix": "默认",
        "select_invalid": "输入无效，请重新输入。",
        "selected_title": "已选择以下模型：",
        "total_size": "预计总下载量",
        "install_to": "以上模型将安装到: {root}",
        "confirm_start": "按 Enter 开始下载，或输入 n 取消: ",
        "both_splitter_warn": "分词模型只能二选一，已保留 {keep} 并跳过另一个。",
        "skip_exists": "已存在相同模型，跳过下载: {dest}",
        "already_installed": "已存在，跳过",
        "dir_exists_diff": "目标目录已存在但内容与模型不一致: {dest}\n可能不是同一模型。是否覆盖并重新下载？[y/N]: ",
        "all_existing": "所选模型均已存在，无需下载。",
        "download_start": "开始下载模型...",
        "downloading": "下载:",
        "download_done": "下载完成，开始移动并重命名...",
        "installed": "已安装:",
        "all_done": "全部完成。",
        "cancelled": "已取消。",
        "download_failed": "下载失败:",
        "retry_info": "下载 {repo_id} 失败（{reason}），{delay}s 后重试（{attempt}/{max_retries}）...",
        "reason_timeout": "超时（{timeout}s）",
        "download_abort": "以下模型多次重试后仍下载失败：",
        "download_plan": "并发下载 {workers} 个模型 · 单次超时 {timeout} · 失败最多重试 {retries} 次",
    },
    "en": {
        "script_description": "Download DeviLeo models from ModelScope and place them under models\\.",
        "root_help": "Project root path. models\\ will be created under this path. Default: current directory.",
        "splitter_help": "Pre-select the splitter model (zh or en) as the default choice.",
        "missing_sdk": "ModelScope SDK not found. Install it first: pip install modelscope",
        "root_prompt": "Enter the GameAssistantToolServer directory (leave empty to use ./models under the current directory)",
        "root_invalid": "Invalid path: it exists but is not a directory. Please try again.",
        "model_list_title": "Available models (enter numbers to choose what to download):",
        "checkbox_title": "Available models",
        "size_label": "Size",
        "dest_label": "Destination",
        "checkbox_hint": "↑/↓ move    Space toggle    a select all    Enter confirm    q/0 cancel",
        "footer_summary": "Selected {count} · estimated download {size}",
        "checked_count": "Selected {count} models:",
        "select_prompt": "Enter model numbers to download (supports 1,3-5; all=everything, 0=cancel): ",
        "default_prefix": "default",
        "select_invalid": "Invalid input. Please try again.",
        "selected_title": "Selected models:",
        "total_size": "Estimated total download",
        "install_to": "Models above will be installed under: {root}",
        "confirm_start": "Press Enter to start downloading, or type n to cancel: ",
        "both_splitter_warn": "Only one splitter model is allowed. Keeping {keep}, skipping the other.",
        "skip_exists": "Same model already exists, skipping download: {dest}",
        "already_installed": "exists, skipped",
        "dir_exists_diff": "Destination already exists but its content does not match the model: {dest}\nIt may not be the same model. Overwrite and re-download? [y/N]: ",
        "all_existing": "All selected models already exist; nothing to download.",
        "download_start": "Starting model download...",
        "downloading": "Downloading:",
        "download_done": "Download finished. Moving and renaming...",
        "installed": "Installed:",
        "all_done": "Done.",
        "cancelled": "Cancelled.",
        "download_failed": "Download failed:",
        "retry_info": "Download of {repo_id} failed ({reason}). Retrying in {delay}s ({attempt}/{max_retries})...",
        "reason_timeout": "timeout after {timeout}s",
        "download_abort": "Some models still failed to download after retries:",
        "download_plan": "Concurrent downloads: {workers} · per-attempt timeout: {timeout} · max retries: {retries}",
    },
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Download DeviLeo models from ModelScope and place them under models\\."
    )
    parser.add_argument(
        "--lang",
        choices=["zh", "en"],
        help="Script language. If omitted, asks interactively at startup.",
    )
    parser.add_argument(
        "--splitter",
        choices=["zh", "en"],
        help="Pre-select the splitter model (zh or en) as the default choice.",
    )
    parser.add_argument(
        "--root",
        default=None,
        help="Project root path. models\\ will be created under this path. If omitted, asks interactively (empty = current directory).",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=3,
        help="Number of models to download concurrently (default: 3). Set 1 to download one at a time.",
    )
    parser.add_argument(
        "--retries",
        type=int,
        default=3,
        help="Max retries per model when a download attempt fails or times out (default: 3).",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=1800,
        help="Per-attempt download timeout in seconds; 0 disables the timeout (default: 1800).",
    )
    return parser.parse_args()


def tr(lang: str, key: str) -> str:
    return MESSAGES[lang][key]


# ---------------------------------------------------------------------------
# 终端美化工具（仅标准库 ANSI 转义 + Unicode 字符，无第三方依赖）
# ---------------------------------------------------------------------------
_USE_COLOR = False
C_RESET = "\033[0m"
C_BOLD = "\033[1m"
C_DIM = "\033[2m"
C_RED = "\033[31m"
C_GREEN = "\033[32m"
C_YELLOW = "\033[33m"
C_CYAN = "\033[36m"


def _paint(text: str, code: str) -> str:
    """给文本上色；非彩色终端（管道 / 日志）返回原文，避免转义序列污染输出。"""
    if not _USE_COLOR or not code:
        return text
    return f"{code}{text}{C_RESET}"


_PRINT_LOCK = threading.Lock()


def _locked_print(*args, **kwargs) -> None:
    """多线程下载时给控制台输出加锁，避免多条并发输出互相交错。"""
    with _PRINT_LOCK:
        print(*args, **kwargs)


def ensure_utf8_output() -> None:
    """Windows 下当输出被重定向（管道 / 日志文件）时，改用 UTF-8 避免中文打印崩溃。"""
    global _USE_COLOR
    if sys.platform == "win32":
        try:
            for stream in (sys.stdout, sys.stderr):
                if stream is not None and not stream.isatty():
                    stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    _USE_COLOR = sys.stdout.isatty()


def choose_language(lang_arg: str | None) -> str | None:
    """选择脚本语言。交互终端用方向键+回车单选；非交互环境退回编号输入。取消返回 None。"""
    if lang_arg in {"zh", "en"}:
        return lang_arg

    if sys.stdin.isatty() and sys.stdout.isatty():
        result = choose_option(
            "请选择脚本语言 / Choose script language",
            [("中文", "zh"), ("English", "en")],
            "↑/↓ 移动 · 回车 确认 · q 取消    ↑/↓ move · Enter confirm · q cancel",
        )
        if result is None:
            print(_paint("\n已取消 / Cancelled.", C_YELLOW))
        return result

    while True:
        _print_box(
            "请选择脚本语言 / Choose script language",
            [("1) 中文", C_GREEN), ("2) English", C_CYAN)],
        )
        choice = input(_paint("  输入 1 或 2 / Enter 1 or 2: ", C_CYAN)).strip()
        if choice == "1":
            return "zh"
        if choice == "2":
            return "en"
        print(_paint("  输入无效，请重试。 / Invalid input. Please try again.", C_RED))


def resolve_root(root_arg: str | None, lang: str) -> Path:
    """确定项目根目录。未指定 --root 时交互询问；留空则用当前目录（模型落在 ./models）。"""
    if root_arg is not None:
        return Path(root_arg).resolve()
    while True:
        cols = shutil.get_terminal_size((80, 24)).columns
        title = tr(lang, "root_prompt")
        # 输入行需要容纳路径，框宽以标题为准但保证一定宽度，避免输入换行破坏框
        max_w = max(_display_width(title), 54)
        width = min(max(max_w + 8, 30), cols, 100)
        inner = width - 4
        dash = "─" * (width - 2)
        print(_paint(f"╭{dash}╮", C_CYAN))
        print(_box_row(title, inner, C_BOLD + C_CYAN))
        print(_paint(f"├{dash}┤", C_CYAN))
        if _USE_COLOR:
            # 输入行与底部边框作为普通行先完整打印（底部边框一定在屏幕上），
            # 再把光标上移+右移到提示词后输入，输入只是填充进去。
            _enable_ansi()
            prompt = "  路径 > "
            print(_box_row(prompt, inner))
            print(_paint(f"╰{dash}╯", C_CYAN))
            sys.stdout.write("\033[2A")
            sys.stdout.write(f"\033[{_display_width('│ ') + _display_width(prompt)}C")
            sys.stdout.flush()
            typed = input()
            print()  # 从输入行换行到干净的一行，避免覆盖底部边框
        else:
            print(_paint(f"╰{dash}╯", C_CYAN))
            typed = input(_paint("  路径 > ", C_CYAN))
        raw = typed.strip()
        if not raw:
            return Path(".").resolve()
        path = Path(raw)
        if path.exists() and not path.is_dir():
            print(_paint(tr(lang, "root_invalid"), C_RED))
            continue
        return path.resolve()


def ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def human_size(num: int) -> str:
    value = float(num)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024 or unit == "TB":
            if unit == "B":
                return f"{int(value)} B"
            return f"{value:.1f} {unit}"
        value /= 1024
    return "?"


def parse_indices(text: str, max_idx: int) -> list[int] | None:
    """
    解析选择输入，如 "1,3-5"。返回排好序的唯一编号列表。
    输入 "all" 返回全部；输入 "0" 返回空列表表示取消；非法输入返回 None。
    """
    text = text.strip().lower()
    if text in {"all", "a", "*"}:
        return list(range(1, max_idx + 1))
    if text in {"0", "q", "quit", "cancel", "exit"}:
        return []
    result: list[int] = []
    for part in text.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            lo_s, _, hi_s = part.partition("-")
            lo_s, hi_s = lo_s.strip(), hi_s.strip()
            if not (lo_s.isdigit() and hi_s.isdigit()):
                return None
            lo, hi = int(lo_s), int(hi_s)
            if lo < 1 or hi > max_idx or lo > hi:
                return None
            result.extend(range(lo, hi + 1))
        else:
            if not part.isdigit():
                return None
            value = int(part)
            if value < 1 or value > max_idx:
                return None
            result.append(value)
    if not result:
        return None
    return sorted(set(result))


def resolve_splitter(chosen: list[dict], lang: str, preferred: str | None) -> list[dict]:
    """分词模型二选一：如果同时选了 zh 和 en，只保留一个。"""
    splitters = [e for e in chosen if e.get("splitter")]
    if len(splitters) > 1:
        keep = preferred if preferred in {"zh", "en"} else "zh"
        chosen = [e for e in chosen if not (e.get("splitter") and e.get("splitter") != keep)]
        kept_repo = next(e["repo_id"] for e in chosen if e.get("splitter"))
        print(tr(lang, "both_splitter_warn").format(keep=kept_repo))
    return chosen


def dir_size_bytes(path: Path) -> int:
    """递归统计目录内所有文件的总字节数。"""
    total = 0
    for p in path.rglob("*"):
        if p.is_file():
            try:
                total += p.stat().st_size
            except OSError:
                pass
    return total


def _is_same_model(dest: Path, entry: dict) -> bool:
    """判断目标目录里是否已经是同一个模型。"""
    marker = dest / ".modelscope_model_id"
    if marker.is_file():
        try:
            if marker.read_text(encoding="utf-8", errors="ignore").strip() == entry["repo_id"]:
                return True
        except OSError:
            pass
        return False  # 有标记但 repo 不同 → 不是同一模型
    # 无标记（如手动放置的模型）：目录大小在预期 ±10% 内视为相同
    expected = entry["size_bytes"]
    actual = dir_size_bytes(dest)
    return expected > 0 and actual > 0 and abs(actual - expected) / expected <= 0.10


def should_download(entry: dict, dest: Path, lang: str) -> bool:
    """返回 True 表示需要下载该模型；False 表示跳过。"""
    if not dest.exists():
        return True
    if _is_same_model(dest, entry):
        print(_paint(tr(lang, "skip_exists").format(dest="\\".join(entry["dest"])), C_YELLOW))
        return False
    if dir_size_bytes(dest) == 0:
        return True  # 空目录，直接下载
    answer = input(
        _paint(tr(lang, "dir_exists_diff").format(dest="\\".join(entry["dest"])) + " ", C_YELLOW)
    ).strip().lower()
    return answer in {"y", "yes", "是"}


def install_model(src: Path, dest: Path, repo_id: str) -> None:
    if dest.exists():
        shutil.rmtree(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(src), str(dest))
    try:
        (dest / ".modelscope_model_id").write_text(repo_id, encoding="utf-8")
    except OSError:
        pass


def _download_worker(repo_id: str, cache_dir: str, result_queue: mp.Queue) -> None:
    try:
        if snapshot_download is None:
            result_queue.put(("error", "modelscope SDK not available in worker process"))
            return
        local_path = snapshot_download(repo_id, cache_dir=cache_dir)
        result_queue.put(("ok", str(local_path)))
    except BaseException as exc:  # noqa: BLE001
        result_queue.put(("error", repr(exc)))


class _StopDownload(Exception):
    """Ctrl+C 触发后用于终止下载线程的内部信号，不做重试。"""


def _terminate_process(proc: mp.Process) -> None:
    """终止下载子进程：先 terminate，必要时再 kill。"""
    if proc.is_alive():
        proc.terminate()
        proc.join(timeout=5)
        if proc.is_alive():
            proc.kill()
            proc.join(timeout=2)


def _download_attempt(
    repo_id: str, cache_dir: Path, timeout: float | None, stop_event: threading.Event
) -> Path:
    """单次下载尝试：独立子进程执行，可被 Ctrl+C 打断，也可按 timeout 超时中止。"""
    result_queue: mp.Queue = mp.Queue()
    proc = mp.Process(
        target=_download_worker,
        args=(repo_id, str(cache_dir), result_queue),
        daemon=False,
    )
    proc.start()

    deadline = time.monotonic() + timeout if timeout else None
    try:
        while proc.is_alive():
            if stop_event.is_set():
                break
            if deadline is not None:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    break
                proc.join(timeout=min(0.2, remaining))
            else:
                proc.join(timeout=0.2)
    except KeyboardInterrupt:
        _terminate_process(proc)
        raise

    if proc.is_alive():  # 超时或 Ctrl+C
        _terminate_process(proc)
        if stop_event.is_set():
            raise _StopDownload
        raise TimeoutError(f"download of {repo_id} timed out after {timeout:g}s")

    if proc.exitcode is None:
        raise RuntimeError("download process ended unexpectedly")

    try:
        status, payload = result_queue.get_nowait()
    except Empty:
        if proc.exitcode == 0:
            raise RuntimeError("download process returned no result")
        raise RuntimeError(f"download process exited with code {proc.exitcode}")

    if status != "ok":
        raise RuntimeError(payload)
    return Path(payload).resolve()


def _sleep_interruptible(seconds: float, stop_event: threading.Event) -> None:
    """分片睡眠：可被 Ctrl+C（stop_event）立即打断。"""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if stop_event.is_set():
            return
        time.sleep(min(0.2, end - time.monotonic()))


def download_with_retry(
    repo_id: str,
    cache_dir: Path,
    lang: str,
    timeout: float | None,
    max_retries: int,
    stop_event: threading.Event,
) -> Path:
    """带重试的下载：单次失败 / 超时后重试，超过 max_retries 次抛最后一次异常。"""
    attempt = 0
    while True:
        try:
            return _download_attempt(repo_id, cache_dir, timeout, stop_event)
        except _StopDownload:
            raise
        except KeyboardInterrupt:
            raise
        except Exception as exc:  # noqa: BLE001
            if stop_event.is_set():
                raise
            attempt += 1
            if attempt > max_retries:
                raise
            if isinstance(exc, TimeoutError):
                timeout_txt = f"{timeout:g}" if timeout else "?"
                reason = tr(lang, "reason_timeout").format(timeout=timeout_txt)
            else:
                reason = str(exc)
            delay = min(2 ** attempt, 15)
            _locked_print(
                _paint(
                    tr(lang, "retry_info").format(
                        repo_id=repo_id, reason=reason, delay=delay,
                        attempt=attempt, max_retries=max_retries,
                    ),
                    C_YELLOW,
                )
            )
            _sleep_interruptible(delay, stop_event)


def choose_models(lang: str, default_selection: set[int]) -> list[dict]:
    """选择要下载的模型。交互终端用方向键+空格勾选，否则退化为编号输入。"""
    if sys.stdin.isatty() and sys.stdout.isatty():
        term = shutil.get_terminal_size((80, 24))
        # 框线列表：顶部/标题/分隔/底部 + 每模型 1 行 + 汇总 + 提示
        needed = len(MODEL_ENTRIES) + 7
        if term.lines >= 15 and term.columns >= 40:
            indices = choose_models_checkbox(lang, default_selection)
            return [MODEL_ENTRIES[i - 1] for i in indices] if indices else []
    return choose_models_numeric(lang, default_selection)


def choose_models_numeric(lang: str, default_selection: set[int]) -> list[dict]:
    """编号输入选择要下载的模型，返回对应的模型条目。"""
    while True:
        rows: list[tuple[str, str | None]] = []
        for i, entry in enumerate(MODEL_ENTRIES, 1):
            group = entry["group"][lang]
            size = entry["size"]
            dest = "\\".join(entry["dest"])
            rows.append((f"[{i:>2}] [{group}] {entry['repo_id']}  ({size})  ->  {dest}", None))
        _print_box(tr(lang, "model_list_title"), rows)

        prompt = tr(lang, "select_prompt")
        if default_selection:
            hint = ", ".join(str(x) for x in sorted(default_selection))
            prompt += f" [{tr(lang, 'default_prefix')}: {hint}]"
        raw = input(_paint(prompt + " ", C_CYAN)).strip()

        if not raw and default_selection:
            indices = sorted(default_selection)
        else:
            parsed = parse_indices(raw, len(MODEL_ENTRIES))
            if parsed is None:
                print(_paint(tr(lang, "select_invalid"), C_RED))
                continue
            if not parsed:
                return []  # 取消
            indices = parsed

        return [MODEL_ENTRIES[i - 1] for i in indices]


# ---------------------------------------------------------------------------
# 复选框式选择（方向键 + 空格）
# ---------------------------------------------------------------------------
def _enable_ansi() -> None:
    """Windows 控制台启用 ANSI 转义支持（光标移动 / 清屏）。"""
    if sys.platform == "win32":
        try:
            os.system("")
        except Exception:
            pass


def _display_width(text: str) -> int:
    width = 0
    for ch in text:
        width += 2 if ord(ch) > 0x2E80 else 1
    return width


def _fit_line(text: str, max_width: int) -> str:
    """把一行截断到终端宽度，避免折行破坏重绘。"""
    if max_width <= 0 or _display_width(text) <= max_width:
        return text
    out = ""
    width = 0
    for ch in text:
        cw = 2 if ord(ch) > 0x2E80 else 1
        if width + cw > max_width - 1:
            return out + "…"
        out += ch
        width += cw
    return out


def _box_layout(*content_lines: str) -> tuple[int, int, str]:
    """按最长内容自适应框宽。返回 (width, inner, dash)。"""
    cols = shutil.get_terminal_size((80, 24)).columns
    max_w = max((_display_width(t) for t in content_lines), default=0)
    width = min(max(max_w + 8, 30), cols, 100)
    inner = width - 4
    return width, inner, "─" * (width - 2)


def _box_row(content: str, inner: int, color: str = "") -> str:
    """构造一行框内容（含左右边框）。"""
    fitted = _fit_line(content, inner)
    body = _paint(fitted, color) if color else fitted
    pad = inner - _display_width(fitted)
    return f"{_paint('│', C_CYAN)} {body}{' ' * pad} {_paint('│', C_CYAN)}"


def _print_box(title: str, rows: list[tuple[str, str | None]], footer: str | None = None) -> None:
    """打印一个带标题、行、可选页脚的一次性边框区块。row = (文本, 颜色码或 None)。
    框宽按最长内容自适应，上限为终端宽度与 100。"""
    texts = [title] + [t for t, _ in rows] + ([footer] if footer is not None else [])
    width, inner, dash = _box_layout(*texts)
    print(_paint(f"╭{dash}╮", C_CYAN))
    print(_box_row(title, inner, C_BOLD + C_CYAN))
    print(_paint(f"├{dash}┤", C_CYAN))
    for text, color in rows:
        print(_box_row(text, inner, color))
    if footer is not None:
        print(_paint(f"├{dash}┤", C_CYAN))
        print(_box_row(footer, inner, C_YELLOW))
    print(_paint(f"╰{dash}╯", C_CYAN))


def _checkbox_lines(selected: set[int], cursor: int, lang: str) -> list[str]:
    cols = shutil.get_terminal_size((80, 24)).columns
    width = min(cols, 100)          # 框线宽度（不超过终端宽度）
    inner = width - 4               # 内容区宽度（去掉左右边框）

    def border(left: str, right: str) -> str:
        return _paint(f"{left}{'─' * (width - 2)}{right}", C_CYAN)

    def row(content: str, color: str = "") -> str:
        fitted = _fit_line(content, inner)
        body = _paint(fitted, color) if color else fitted
        pad = inner - _display_width(fitted)
        return f"{_paint('│', C_CYAN)} {body}{' ' * pad} {_paint('│', C_CYAN)}"

    lines: list[str] = [
        border("╭", "╮"),
        row(tr(lang, "checkbox_title"), C_BOLD + C_CYAN),
        border("├", "┤"),
    ]
    for i, entry in enumerate(MODEL_ENTRIES):
        idx = i + 1
        selected_flag = idx in selected
        marker = "●" if selected_flag else "○"
        arrow = "▶" if i == cursor else " "
        size = entry["size"]
        dest = "\\".join(entry["dest"])
        group = entry["group"][lang]
        plain = f"{arrow} {marker} [{group}] {entry['repo_id']}  {size}  →  {dest}"
        if i == cursor:
            lines.append(row(plain, "\033[7m"))      # 当前行反色高亮
        elif selected_flag:
            lines.append(row(plain, C_GREEN))        # 已选绿色
        else:
            lines.append(row(plain))                  # 未选默认色

    total_bytes = sum(e["size_bytes"] for i, e in enumerate(MODEL_ENTRIES, 1) if i in selected)
    footer = tr(lang, "footer_summary").format(count=len(selected), size=human_size(total_bytes))
    lines.append(border("├", "┤"))
    lines.append(row(footer, C_YELLOW))
    lines.append(border("╰", "╯"))
    lines.append(_fit_line(tr(lang, "checkbox_hint"), cols))
    return lines


def _render_checkbox_list(lines: list[str]) -> None:
    sys.stdout.write("\n".join(lines) + "\n")
    sys.stdout.flush()


def _redraw_checkbox_list(lines: list[str], prev_lines: int) -> None:
    sys.stdout.write(f"\033[{prev_lines}A\033[J" + "\n".join(lines) + "\n")
    sys.stdout.flush()


def _clear_checkbox_list(prev_lines: int) -> None:
    if prev_lines > 0:
        sys.stdout.write(f"\033[{prev_lines}A\033[J")
        sys.stdout.flush()


def _clear_screen() -> None:
    sys.stdout.write("\033[2J\033[H")
    sys.stdout.flush()


def _read_key_win() -> str:
    try:
        ch = msvcrt.getwch()
    except Exception:
        return "enter"
    if ch in ("\x00", "\xe0"):  # 方向键 / 功能键
        try:
            ch2 = msvcrt.getwch()
        except Exception:
            return "enter"
        return {"H": "up", "P": "down", "K": "left", "M": "right"}.get(ch2, ch2.lower())
    if ch == " ":
        return "space"
    if ch == "\r":
        return "enter"
    if ch == "\x1b":
        return "esc"
    return ch.lower()


def _read_key_posix() -> str:
    import termios
    import tty

    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        ch = sys.stdin.read(1)
        if ch == "\x1b":
            rest = sys.stdin.read(2)
            if rest and rest[0] == "[":
                return {"A": "up", "B": "down", "C": "right", "D": "left"}.get(rest[1:], rest[1:])
            return "esc"
        if ch == " ":
            return "space"
        if ch in ("\r", "\n"):
            return "enter"
        return ch.lower()
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)


def _read_key() -> str:
    if msvcrt is not None:
        return _read_key_win()
    return _read_key_posix()


def choose_models_checkbox(lang: str, default_selection: set[int]) -> list[int]:
    """方向键/空格勾选的交互列表，回车确认。返回 1 基编号列表；取消返回空列表。"""
    n = len(MODEL_ENTRIES)
    selected = set(default_selection)
    cursor = 0
    _enable_ansi()
    _clear_screen()
    lines = _checkbox_lines(selected, cursor, lang)
    _render_checkbox_list(lines)
    prev = len(lines)

    while True:
        key = _read_key()
        if key == "up":
            cursor = (cursor - 1) % n
        elif key == "down":
            cursor = (cursor + 1) % n
        elif key == "space":
            idx = cursor + 1
            if idx in selected:
                selected.discard(idx)
            else:
                selected.add(idx)
        elif key == "a":
            if len(selected) == n:
                selected = set()
            else:
                selected = set(range(1, n + 1))
        elif key in ("q", "0", "esc"):
            _clear_checkbox_list(prev)
            return []
        elif key == "enter":
            _clear_checkbox_list(prev)
            print(_paint(tr(lang, "checked_count").format(count=len(selected)), C_GREEN))
            return sorted(selected)
        else:
            continue
        lines = _checkbox_lines(selected, cursor, lang)
        _redraw_checkbox_list(lines, prev)
        prev = len(lines)


def _option_lines(title: str, options: list[tuple[str, str]], cursor: int, hint: str = "") -> list[str]:
    """单选菜单的框线渲染：选项 = (标签, 值)，当前项反色高亮。框宽按内容自适应。"""
    cols = shutil.get_terminal_size((80, 24)).columns
    content_lines = [title] + [label for label, _ in options]
    max_w = max((_display_width(t) for t in content_lines), default=0)
    width = min(max(max_w + 8, 30), cols, 100)
    inner = width - 4

    def border(left: str, right: str) -> str:
        return _paint(f"{left}{'─' * (width - 2)}{right}", C_CYAN)

    def row(content: str, color: str = "") -> str:
        fitted = _fit_line(content, inner)
        body = _paint(fitted, color) if color else fitted
        pad = inner - _display_width(fitted)
        return f"{_paint('│', C_CYAN)} {body}{' ' * pad} {_paint('│', C_CYAN)}"

    lines: list[str] = [
        border("╭", "╮"),
        row(title, C_BOLD + C_CYAN),
        border("├", "┤"),
    ]
    for i, (label, _value) in enumerate(options):
        arrow = "▶" if i == cursor else " "
        if i == cursor:
            lines.append(row(f"{arrow} {label}", "\033[7m"))  # 当前项反色高亮
        else:
            lines.append(row(f"  {label}"))
    lines.append(border("╰", "╯"))
    if hint:
        lines.append(_fit_line(hint, cols))
    return lines


def choose_option(title: str, options: list[tuple[str, str]], hint: str = "") -> str | None:
    """单选交互菜单：↑/↓ 移动光标，回车确认当前项。返回选项的值；取消返回 None。"""
    n = len(options)
    if n == 0:
        return None
    cursor = 0
    _enable_ansi()
    _clear_screen()
    lines = _option_lines(title, options, cursor, hint)
    _render_checkbox_list(lines)
    prev = len(lines)

    while True:
        key = _read_key()
        if key == "up":
            cursor = (cursor - 1) % n
        elif key == "down":
            cursor = (cursor + 1) % n
        elif key in ("q", "0", "esc"):
            _clear_checkbox_list(prev)
            return None
        elif key == "enter":
            _clear_checkbox_list(prev)
            return options[cursor][1]
        else:
            continue
        lines = _option_lines(title, options, cursor, hint)
        _redraw_checkbox_list(lines, prev)
        prev = len(lines)


def main() -> int:
    ensure_utf8_output()
    args = parse_args()
    lang = choose_language(args.lang)
    if lang is None:
        return 0

    if snapshot_download is None:
        print(tr(lang, "missing_sdk"), file=sys.stderr)
        return 1

    try:
        project_root = resolve_root(args.root, lang)
        cache_root = project_root / "_modelscope_download_cache"

        default_selection: set[int] = set()
        if args.splitter:
            for i, entry in enumerate(MODEL_ENTRIES, 1):
                if entry.get("splitter") == args.splitter:
                    default_selection.add(i)
                    break

        chosen = choose_models(lang, default_selection)
        if not chosen:
            print(_paint(tr(lang, "cancelled"), C_YELLOW))
            return 0

        chosen = resolve_splitter(chosen, lang, args.splitter)

        # 检查目标目录，区分需要下载 / 已存在
        to_download: list[dict] = []
        skipped: list[dict] = []
        for entry in chosen:
            dest = project_root.joinpath(*entry["dest"])
            if should_download(entry, dest, lang):
                to_download.append(entry)
            else:
                skipped.append(entry)

        # 汇总
        print()
        rows: list[tuple[str, str | None]] = []
        for i, entry in enumerate(chosen, 1):
            dest = "\\".join(entry["dest"])
            if entry in skipped:
                rows.append((f"{i}. {entry['repo_id']}  ->  {dest}  [{tr(lang, 'already_installed')}]", C_DIM))
            else:
                rows.append((f"{i}. {entry['repo_id']}  ({entry['size']})  ->  {dest}", None))
        footer = None
        if to_download:
            total = sum(e["size_bytes"] for e in to_download)
            footer = f"{tr(lang, 'total_size')}: {human_size(total)}"
        _print_box(tr(lang, "selected_title"), rows, footer)
        print(_paint(tr(lang, "install_to").format(root=project_root), C_DIM))

        if not to_download:
            print(_paint(tr(lang, "all_existing"), C_DIM))
            return 0

        confirm = input(_paint(tr(lang, "confirm_start") + " ", C_GREEN)).strip().lower()
        if confirm in {"n", "no", "0", "q", "quit", "cancel"}:
            print(_paint(tr(lang, "cancelled"), C_YELLOW))
            return 0

        ensure_dir(cache_root)
        downloaded_paths: dict[str, Path] = {}
        failures: list[tuple[dict, BaseException]] = []
        print(_paint(tr(lang, "download_start"), C_BOLD))
        for entry in to_download:
            print(f'{_paint(tr(lang, "downloading"), C_CYAN)} {entry["repo_id"]}')

        timeout: float | None = args.timeout if args.timeout and args.timeout > 0 else None
        max_workers = max(1, min(args.workers if args.workers > 0 else 1, len(to_download)))
        timeout_txt = f"{timeout:g}s" if timeout else "∞"
        print(_paint(
            tr(lang, "download_plan").format(
                workers=max_workers, timeout=timeout_txt, retries=args.retries
            ),
            C_DIM,
        ))

        stop_event = threading.Event()
        pool = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="model-dl")
        try:
            futures = {
                pool.submit(
                    download_with_retry, entry["repo_id"], cache_root, lang,
                    timeout, args.retries, stop_event,
                ): entry
                for entry in to_download
            }
            for future in as_completed(futures):
                entry = futures[future]
                try:
                    downloaded_paths[entry["repo_id"]] = future.result()
                except _StopDownload:
                    raise
                except Exception as exc:  # noqa: BLE001
                    failures.append((entry, exc))
        except KeyboardInterrupt:
            stop_event.set()
            raise
        finally:
            pool.shutdown(wait=True, cancel_futures=True)

        print(_paint(tr(lang, "download_done"), C_BOLD))

        # 已成功下载的模型先安装到位；失败的模型保留下载缓存，便于下次续传
        for entry in to_download:
            repo_id = entry["repo_id"]
            if repo_id not in downloaded_paths:
                continue
            src = downloaded_paths[repo_id]
            dest = project_root.joinpath(*entry["dest"])
            install_model(src, dest, repo_id)
            print(f'{_paint(tr(lang, "installed"), C_GREEN)} {repo_id} -> {dest}')

        if failures:
            print(_paint(tr(lang, "download_abort"), C_RED))
            for entry, exc in failures:
                print(_paint(f'- {entry["repo_id"]}: {exc}', C_RED))
            return 1

        # 模型已全部移入 models\ 目录，清理下载缓存
        try:
            shutil.rmtree(cache_root)
        except OSError:
            pass

        print(_paint(tr(lang, "all_done"), C_GREEN))
        return 0
    except RuntimeError as exc:
        print(f'{tr(lang, "download_failed")} {exc}', file=sys.stderr)
        return 1
    except (KeyboardInterrupt, _StopDownload):
        print(f"\n{tr(lang, 'cancelled')}", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
