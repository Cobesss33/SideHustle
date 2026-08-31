"""Optional speech-to-text: turns a video's audio into an .srt subtitle file
using faster-whisper. Only imported when captions are actually requested, so
the rest of the pipeline works without this (heavier) dependency installed.
"""

from __future__ import annotations

from pathlib import Path


def _format_timestamp(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def transcribe_to_srt(video_path: Path, srt_path: Path, model_size: str = "base") -> Path:
    try:
        from faster_whisper import WhisperModel
    except ImportError as e:
        raise RuntimeError(
            "faster-whisper isn't installed. Run `pip install faster-whisper` "
            "to enable auto-captions."
        ) from e

    model = WhisperModel(model_size)
    segments, _ = model.transcribe(str(video_path))

    lines = []
    for i, seg in enumerate(segments, start=1):
        lines.append(str(i))
        lines.append(f"{_format_timestamp(seg.start)} --> {_format_timestamp(seg.end)}")
        lines.append(seg.text.strip())
        lines.append("")

    srt_path.parent.mkdir(parents=True, exist_ok=True)
    srt_path.write_text("\n".join(lines), encoding="utf-8")
    return srt_path
