"""Burns an .srt subtitle file into a video using ffmpeg's subtitles filter,
styled for vertical social video (large, centered, high-contrast text)."""

from __future__ import annotations

from pathlib import Path

from . import ffmpeg_utils
from .plan import Captions


def _escape_for_filter(path: Path) -> str:
    # ffmpeg's filtergraph parser treats ':' and '\' specially in paths.
    return str(path).replace("\\", "/").replace(":", r"\:")


def burn_captions(video_path: Path, srt_path: Path, out_path: Path, style: Captions) -> None:
    ffmpeg_utils.require_binary("ffmpeg")

    alignment = 2 if style.position == "bottom" else 6  # ASS numpad alignment
    force_style = (
        f"FontSize={style.font_size},"
        f"PrimaryColour={style.font_color},"
        f"OutlineColour={style.outline_color},"
        f"BorderStyle=1,Outline=2,Alignment={alignment}"
    )
    subs_filter = f"subtitles={_escape_for_filter(srt_path)}:force_style='{force_style}'"

    out_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y",
        "-i", str(video_path),
        "-vf", subs_filter,
        "-c:a", "copy",
        str(out_path),
    ]
    ffmpeg_utils.run(cmd)
