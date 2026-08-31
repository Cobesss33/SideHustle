"""Command-line entry point for the editing pipeline.

    python -m pipeline.cli doctor
    python -m pipeline.cli init <project>
    python -m pipeline.cli probe <project>
    python -m pipeline.cli thumbnails <project> [--clip NAME] [--count N]
    python -m pipeline.cli plan-template <project>
    python -m pipeline.cli build <project> [--plan PATH]
    python -m pipeline.cli transcribe <project> --input VIDEO [--model base]
    python -m pipeline.cli captions <project> --input VIDEO --srt SRT [--out NAME]

See README.md for the full workflow this is meant to be used in.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import ffmpeg_utils, editor, probe as probe_mod, thumbnails as thumb_mod
from .plan import Captions, Clip, EditPlan, OutputFormat

ROOT = Path(__file__).resolve().parent.parent
INBOX = ROOT / "inbox"
OUTPUT = ROOT / "output"

BRIEF_TEMPLATE = """\
# {project}

## Idea
What's this video about? What's the hook in the first 2 seconds?

## Platform & format
e.g. TikTok/Reels/Shorts, vertical 9:16, target length 20-40s

## Must-include moments
List specific clips/timestamps you definitely want used, if you know them.

## Tone
e.g. fast-paced, funny, calm/aesthetic, voiceover-driven

## Captions
Want auto-captions burned in? yes/no
"""


def cmd_doctor(_args: argparse.Namespace) -> None:
    ok = True
    for binary in ("ffmpeg", "ffprobe"):
        try:
            path = ffmpeg_utils.require_binary(binary)
            print(f"[ok] {binary} -> {path}")
        except ffmpeg_utils.FFmpegNotFoundError as e:
            ok = False
            print(f"[missing] {e}")
    try:
        import faster_whisper  # noqa: F401
        print("[ok] faster-whisper installed (auto-captions available)")
    except ImportError:
        print("[optional] faster-whisper not installed (needed only for auto-captions)")
    if not ok:
        sys.exit(1)


def cmd_init(args: argparse.Namespace) -> None:
    project_dir = INBOX / args.project
    project_dir.mkdir(parents=True, exist_ok=True)
    brief_path = project_dir / "brief.md"
    if brief_path.exists():
        print(f"{brief_path} already exists, leaving it alone.")
    else:
        brief_path.write_text(BRIEF_TEMPLATE.format(project=args.project))
        print(f"Created {brief_path}")
    print(f"Drop your raw clips into {project_dir}/ and fill out brief.md")


def cmd_probe(args: argparse.Namespace) -> None:
    project_dir = INBOX / args.project
    results = probe_mod.probe_project(project_dir)
    print(json.dumps(results, indent=2))


def cmd_thumbnails(args: argparse.Namespace) -> None:
    project_dir = INBOX / args.project
    out_dir = project_dir / ".thumbs"
    clips = probe_mod.list_clips(project_dir)
    if args.clip:
        clips = [c for c in clips if c.name == args.clip]
        if not clips:
            print(f"No clip named {args.clip} in {project_dir}")
            sys.exit(1)

    for clip in clips:
        paths = thumb_mod.extract_thumbnails(clip, out_dir, count=args.count)
        print(f"{clip.name}: {len(paths)} frames -> {out_dir}/")


def cmd_plan_template(args: argparse.Namespace) -> None:
    project_dir = INBOX / args.project
    clips = probe_mod.list_clips(project_dir)
    if not clips:
        print(f"No video clips found in {project_dir}")
        sys.exit(1)

    plan_clips = []
    for c in clips:
        duration = probe_mod.probe_clip(c)["duration"]
        plan_clips.append(Clip(src=c.name, start=0.0, end=duration))

    plan = EditPlan(
        project=args.project,
        clips=plan_clips,
        output="final.mp4",
        format=OutputFormat(),
        captions=Captions(),
    )
    out_path = project_dir / "edit_plan.json"
    plan.save(out_path)
    print(f"Wrote starter plan (whole clips, in file order) to {out_path}")
    print("Edit start/end/order/transitions by hand, or have Claude rewrite it based on brief.md.")


def cmd_build(args: argparse.Namespace) -> None:
    project_dir = INBOX / args.project
    plan_path = Path(args.plan) if args.plan else project_dir / "edit_plan.json"
    plan = EditPlan.load(plan_path)

    out_path = OUTPUT / plan.project / plan.output
    editor.build(plan, project_dir, out_path)
    print(f"Rendered {out_path}")

    if plan.captions.enabled and plan.captions.srt_path:
        from . import captions as captions_mod
        srt_path = project_dir / plan.captions.srt_path
        captioned_path = out_path.with_stem(out_path.stem + "_captioned")
        captions_mod.burn_captions(out_path, srt_path, captioned_path, plan.captions)
        print(f"Rendered captioned version {captioned_path}")


def cmd_transcribe(args: argparse.Namespace) -> None:
    from . import transcribe as transcribe_mod

    project_dir = INBOX / args.project
    video_path = Path(args.input)
    srt_path = project_dir / (video_path.stem + ".srt")
    transcribe_mod.transcribe_to_srt(video_path, srt_path, model_size=args.model)
    print(f"Wrote {srt_path}")


def cmd_captions(args: argparse.Namespace) -> None:
    from . import captions as captions_mod

    video_path = Path(args.input)
    srt_path = Path(args.srt)
    out_name = args.out or (video_path.stem + "_captioned" + video_path.suffix)
    out_path = video_path.parent / out_name
    captions_mod.burn_captions(video_path, srt_path, out_path, Captions(enabled=True))
    print(f"Wrote {out_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Footage-to-social-post editing pipeline")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("doctor", help="check ffmpeg/ffprobe/optional deps are installed").set_defaults(func=cmd_doctor)

    p = sub.add_parser("init", help="scaffold a new project under inbox/")
    p.add_argument("project")
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("probe", help="print duration/resolution/fps for every clip in a project")
    p.add_argument("project")
    p.set_defaults(func=cmd_probe)

    p = sub.add_parser("thumbnails", help="extract preview frames from clips for visual review")
    p.add_argument("project")
    p.add_argument("--clip", help="only this clip filename")
    p.add_argument("--count", type=int, default=6)
    p.set_defaults(func=cmd_thumbnails)

    p = sub.add_parser("plan-template", help="generate a starter edit_plan.json from a project's clips")
    p.add_argument("project")
    p.set_defaults(func=cmd_plan_template)

    p = sub.add_parser("build", help="render a project's edit_plan.json to output/")
    p.add_argument("project")
    p.add_argument("--plan", help="path to an edit plan JSON (default: inbox/<project>/edit_plan.json)")
    p.set_defaults(func=cmd_build)

    p = sub.add_parser("transcribe", help="generate an .srt from a rendered video's audio")
    p.add_argument("project")
    p.add_argument("--input", required=True, help="path to the video to transcribe")
    p.add_argument("--model", default="base", help="faster-whisper model size (default: base)")
    p.set_defaults(func=cmd_transcribe)

    p = sub.add_parser("captions", help="burn an .srt into a video")
    p.add_argument("project")
    p.add_argument("--input", required=True)
    p.add_argument("--srt", required=True)
    p.add_argument("--out", help="output filename (default: <input>_captioned.<ext>)")
    p.set_defaults(func=cmd_captions)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
