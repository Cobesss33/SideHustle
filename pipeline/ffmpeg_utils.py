"""Thin wrapper around the ffmpeg/ffprobe binaries: presence checks and
subprocess execution with readable error output."""

from __future__ import annotations

import json
import shutil
import subprocess


class FFmpegNotFoundError(RuntimeError):
    pass


def require_binary(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise FFmpegNotFoundError(
            f"'{name}' was not found on PATH. Install ffmpeg "
            "(https://ffmpeg.org/download.html) and make sure it's on PATH, "
            "then re-run."
        )
    return path


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(
            f"Command failed ({result.returncode}): {' '.join(cmd)}\n"
            f"--- stderr ---\n{result.stderr}"
        )
    return result


def ffprobe_json(path: str) -> dict:
    require_binary("ffprobe")
    result = run(
        [
            "ffprobe",
            "-v",
            "error",
            "-print_format",
            "json",
            "-show_format",
            "-show_streams",
            path,
        ]
    )
    return json.loads(result.stdout)
