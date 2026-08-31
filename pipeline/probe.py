"""Inspect raw footage before writing an edit plan: duration, resolution,
fps, and audio presence for every clip in a project's inbox folder."""

from __future__ import annotations

from pathlib import Path

from . import ffmpeg_utils

VIDEO_EXTENSIONS = {".mp4", ".mov", ".m4v", ".avi", ".mkv", ".webm"}


def list_clips(project_dir: Path) -> list[Path]:
    return sorted(
        p for p in project_dir.iterdir()
        if p.is_file() and p.suffix.lower() in VIDEO_EXTENSIONS
    )


def probe_clip(path: Path) -> dict:
    data = ffmpeg_utils.ffprobe_json(str(path))
    video_stream = next((s for s in data["streams"] if s["codec_type"] == "video"), None)
    audio_stream = next((s for s in data["streams"] if s["codec_type"] == "audio"), None)

    fps = None
    if video_stream and video_stream.get("r_frame_rate"):
        num, _, den = video_stream["r_frame_rate"].partition("/")
        if den and int(den) != 0:
            fps = round(int(num) / int(den), 2)

    return {
        "file": path.name,
        "duration": round(float(data["format"]["duration"]), 2),
        "width": video_stream["width"] if video_stream else None,
        "height": video_stream["height"] if video_stream else None,
        "fps": fps,
        "has_audio": audio_stream is not None,
    }


def probe_project(project_dir: Path) -> list[dict]:
    return [probe_clip(p) for p in list_clips(project_dir)]
