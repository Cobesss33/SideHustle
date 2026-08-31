"""Executes an EditPlan: trims each clip to its in/out points, normalizes
everything to one resolution/fps, joins the segments in order (hard cuts or
crossfades), and renders the final output with ffmpeg.
"""

from __future__ import annotations

from pathlib import Path

from . import ffmpeg_utils
from .plan import EditPlan
from .probe import probe_clip


def _clip_filter(index: int, plan: EditPlan, has_audio: bool) -> tuple[str, str, str]:
    """Returns (filter_str, video_label, audio_label) for one clip input."""
    clip = plan.clips[index]
    fmt = plan.format
    v_label = f"v{index}"
    a_label = f"a{index}"

    video = (
        f"[{index}:v]trim=start={clip.start}:end={clip.end},"
        f"setpts=PTS-STARTPTS,"
        f"scale={fmt.width}:{fmt.height}:force_original_aspect_ratio=increase,"
        f"crop={fmt.width}:{fmt.height},setsar=1,fps={fmt.fps}[{v_label}]"
    )

    if has_audio:
        audio = (
            f"[{index}:a]atrim=start={clip.start}:end={clip.end},"
            f"asetpts=PTS-STARTPTS,asetrate=44100,aresample=44100[{a_label}]"
        )
    else:
        # Silent input is the shared anullsrc, fed as the last ffmpeg input.
        audio = (
            f"[{len(plan.clips)}:a]atrim=duration={clip.duration},"
            f"asetpts=PTS-STARTPTS[{a_label}]"
        )

    return f"{video};{audio}", v_label, a_label


def build(plan: EditPlan, source_dir: Path, out_path: Path) -> None:
    ffmpeg_utils.require_binary("ffmpeg")

    audio_flags = [probe_clip(source_dir / c.src)["has_audio"] for c in plan.clips]

    filters: list[str] = []
    inputs: list[str] = []
    for i, clip in enumerate(plan.clips):
        inputs += ["-i", str(source_dir / clip.src)]
        f, _, _ = _clip_filter(i, plan, audio_flags[i])
        filters.append(f)

    if not all(audio_flags):
        inputs += ["-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100"]

    v_chain, a_chain = "v0", "a0"
    v_dur = plan.clips[0].duration

    for i in range(1, len(plan.clips)):
        clip = plan.clips[i]
        v_new, a_new = f"vchain{i}", f"achain{i}"
        if clip.transition == "cut":
            filters.append(f"[{v_chain}][{a_chain}][v{i}][a{i}]concat=n=2:v=1:a=1[{v_new}][{a_new}]")
            v_dur += clip.duration
        else:  # fade
            d = clip.transition_duration
            offset = max(v_dur - d, 0)
            filters.append(f"[{v_chain}][v{i}]xfade=transition=fade:duration={d}:offset={offset}[{v_new}]")
            filters.append(f"[{a_chain}][a{i}]acrossfade=d={d}[{a_new}]")
            v_dur += clip.duration - d
        v_chain, a_chain = v_new, a_new

    filter_complex = ";".join(filters)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        "ffmpeg", "-y",
        *inputs,
        "-filter_complex", filter_complex,
        "-map", f"[{v_chain}]",
        "-map", f"[{a_chain}]",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium",
        "-c:a", "aac", "-b:a", "192k",
        str(out_path),
    ]
    ffmpeg_utils.run(cmd)
