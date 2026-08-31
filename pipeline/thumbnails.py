"""Sample evenly-spaced preview frames from a clip so the footage's actual
content can be reviewed (e.g. via Claude's image-reading) before deciding
which moments belong in the edit."""

from __future__ import annotations

from pathlib import Path

from . import ffmpeg_utils
from .probe import probe_clip


def extract_thumbnails(clip_path: Path, out_dir: Path, count: int = 6) -> list[Path]:
    ffmpeg_utils.require_binary("ffmpeg")
    duration = probe_clip(clip_path)["duration"]
    out_dir.mkdir(parents=True, exist_ok=True)

    stem = clip_path.stem
    outputs: list[Path] = []
    # Evenly spaced timestamps, avoiding the very first/last frame.
    for i in range(count):
        t = duration * (i + 1) / (count + 1)
        out_path = out_dir / f"{stem}_{i:02d}_{t:.1f}s.jpg"
        ffmpeg_utils.run(
            [
                "ffmpeg", "-y",
                "-ss", str(t),
                "-i", str(clip_path),
                "-frames:v", "1",
                "-q:v", "3",
                str(out_path),
            ]
        )
        outputs.append(out_path)
    return outputs
