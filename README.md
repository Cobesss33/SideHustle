# SideHustle — footage-to-social-post editing pipeline

Drop your raw footage and an idea into a project folder, then have Claude
turn it into an edited, captioned video ready for TikTok/Reels/Shorts.

Claude does the creative work — reviewing your footage and brief, deciding
which moments to use and in what order — and writes that decision out as an
`edit_plan.json`. This repo's `pipeline/` package is the deterministic part:
it takes that plan and actually renders it with ffmpeg, so the same edit can
be re-run, tweaked, and reproduced without re-deciding anything.

## One-time setup

```
brew install ffmpeg        # or apt/choco/etc — anything that puts ffmpeg
                            # and ffprobe on PATH
pip install -r requirements.txt
python -m pipeline.cli doctor   # confirms ffmpeg is found
```

Auto-captions are optional and need one more package:
```
pip install faster-whisper
```

## Workflow

1. **Start a project.**
   ```
   python -m pipeline.cli init my-project
   ```
   This creates `inbox/my-project/` with a `brief.md` template.

2. **Drop in your footage.** Copy your raw clips (`.mp4`, `.mov`, etc.)
   directly into `inbox/my-project/`.

3. **Fill out `brief.md`.** What's the idea, the hook, the platform/format,
   any must-include moments, the tone, whether you want captions.

4. **Ask Claude to edit it.** In a Claude Code session in this repo, say
   something like *"edit inbox/my-project"*. Claude will typically:
   - run `probe` to see each clip's duration/resolution
   - run `thumbnails` to sample frames and actually look at the footage
   - read `brief.md`
   - write `inbox/my-project/edit_plan.json` — the ordered list of clips,
     in/out points, transitions, and target format
   - run `build` to render it
   - if you asked for captions: run `transcribe` then bake them in

   You can also do any of these steps yourself — the CLI is plain Python,
   nothing here requires Claude in the loop if you'd rather hand-edit the
   plan.

5. **Review the output** in `output/my-project/`. Not right? Tell Claude
   what to change (or edit `edit_plan.json` yourself) and re-run `build` —
   rendering is cheap to repeat since it's just re-executing the plan.

## CLI reference

```
python -m pipeline.cli doctor                          # check ffmpeg is installed
python -m pipeline.cli init <project>                   # scaffold inbox/<project>/
python -m pipeline.cli probe <project>                  # duration/res/fps per clip
python -m pipeline.cli thumbnails <project> [--count N] # sample frames for review
python -m pipeline.cli plan-template <project>           # generate a starter plan
python -m pipeline.cli build <project> [--plan PATH]     # render the plan
python -m pipeline.cli transcribe <project> --input FILE # -> .srt via whisper
python -m pipeline.cli captions <project> --input FILE --srt FILE  # burn captions
```

## The edit plan format

`inbox/<project>/edit_plan.json`:

```json
{
  "project": "my-project",
  "clips": [
    {"src": "clip1.mp4", "start": 3.2, "end": 9.8, "transition": "cut"},
    {"src": "clip2.mp4", "start": 0.0, "end": 5.0, "transition": "fade", "transition_duration": 0.5}
  ],
  "output": "final.mp4",
  "format": {"width": 1080, "height": 1920, "fps": 30},
  "captions": {"enabled": true, "srt_path": "final.srt", "position": "bottom"}
}
```

- `clips` are joined in list order. `start`/`end` are seconds into the
  source file. `transition: "fade"` crossfades into that clip over
  `transition_duration` seconds; `"cut"` is a hard cut.
- `format` is the output canvas — clips are scaled/cropped to fill it
  (defaults to 1080x1920, i.e. vertical 9:16).
- `captions.srt_path` is relative to the project folder; generate it first
  with `transcribe`.

## Repo layout

```
inbox/<project>/     raw clips (gitignored) + brief.md + edit_plan.json
output/<project>/    rendered videos (gitignored)
pipeline/            the ffmpeg-driving code
tests/                unit tests for the plan/logic (no ffmpeg required)
```

Raw video/audio files and rendered exports are gitignored — this repo
tracks the pipeline code and your briefs/plans, not multi-hundred-MB binary
footage.
