"""Course files are relative to the caller's working directory, never the installation."""
import hashlib
import os
import re
import unicodedata
from pathlib import Path
from typing import Any

DEFAULT_OUTPUT_DIR = "讲义"
TEACHERS_DIR = "teachers"


def safe_component(name: Any, fallback: str = "course") -> str:
    """生成安全的文件/目录名（保留中文）。"""
    text = unicodedata.normalize("NFKC", str(name or "")).strip()
    text = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "-", text)
    text = re.sub(r"\s+", " ", text).strip(" .")
    if not text:
        text = fallback
    reserved = {
        "CON", "PRN", "AUX", "NUL",
        "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7", "COM8", "COM9",
        "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9",
    }
    if text.upper() in reserved:
        text = "_" + text
    return text[:80]


def course_key(directory: Path) -> str:
    """Compare local course directories without publishing the full path in /api/health."""
    canonical = os.path.normcase(str(directory.resolve()))
    return hashlib.sha256(os.fsencode(canonical)).hexdigest()


def local_path(*parts: str) -> Path:
    """Resolve default destinations against the working directory, including symlinks."""
    root = Path.cwd()
    path = root.joinpath(*parts)
    try:
        path.resolve().relative_to(root)
    except ValueError as exc:
        raise ValueError("默认输出位置超出当前工作目录，请检查目录链接：%s" % path) from exc
    return path
