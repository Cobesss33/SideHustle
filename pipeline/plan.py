"""The edit plan: the data structure that captures the creative decisions
(which clips, which in/out points, in what order, what output format) so
that `editor.py` can execute it deterministically with ffmpeg.

Claude (or you, by hand) writes an edit_plan.json for a project after
reviewing the footage and the brief. `pipeline build` turns that plan into
a rendered video.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from pathlib import Path


@dataclass
class Clip:
    src: str  # filename relative to the project's inbox folder
    start: float  # seconds
    end: float  # seconds
    transition: str = "cut"  # "cut" or "fade"
    transition_duration: float = 0.5

    def __post_init__(self) -> None:
        if self.end <= self.start:
            raise ValueError(f"{self.src}: end ({self.end}) must be after start ({self.start})")
        if self.transition not in ("cut", "fade"):
            raise ValueError(f"{self.src}: transition must be 'cut' or 'fade', got {self.transition!r}")

    @property
    def duration(self) -> float:
        return self.end - self.start


@dataclass
class OutputFormat:
    width: int = 1080
    height: int = 1920  # 9:16 vertical, the default for Reels/TikTok/Shorts
    fps: int = 30


@dataclass
class Captions:
    enabled: bool = False
    srt_path: str | None = None  # relative to project folder
    font_size: int = 64
    font_color: str = "&H00FFFFFF"  # ASS BGR: white
    outline_color: str = "&H00000000"  # black outline
    position: str = "bottom"  # "bottom" or "top"


@dataclass
class EditPlan:
    project: str
    clips: list[Clip]
    output: str  # output filename, relative to output/<project>/
    format: OutputFormat = field(default_factory=OutputFormat)
    captions: Captions = field(default_factory=Captions)

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2)

    def save(self, path: Path) -> None:
        path.write_text(self.to_json())

    @staticmethod
    def load(path: Path) -> "EditPlan":
        data = json.loads(path.read_text())
        return EditPlan(
            project=data["project"],
            clips=[Clip(**c) for c in data["clips"]],
            output=data["output"],
            format=OutputFormat(**data.get("format", {})),
            captions=Captions(**data.get("captions", {})),
        )
