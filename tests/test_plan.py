import json
from pathlib import Path

import pytest

from pipeline.plan import Captions, Clip, EditPlan, OutputFormat


def test_clip_duration():
    c = Clip(src="a.mp4", start=2.0, end=5.5)
    assert c.duration == 3.5


def test_clip_rejects_end_before_start():
    with pytest.raises(ValueError):
        Clip(src="a.mp4", start=5.0, end=2.0)


def test_clip_rejects_bad_transition():
    with pytest.raises(ValueError):
        Clip(src="a.mp4", start=0.0, end=1.0, transition="wipe")


def test_plan_round_trip(tmp_path: Path):
    plan = EditPlan(
        project="demo",
        clips=[
            Clip(src="a.mp4", start=0.0, end=3.0),
            Clip(src="b.mp4", start=1.0, end=4.0, transition="fade", transition_duration=0.5),
        ],
        output="final.mp4",
        format=OutputFormat(width=1080, height=1920, fps=30),
        captions=Captions(enabled=True, srt_path="final.srt"),
    )

    path = tmp_path / "edit_plan.json"
    plan.save(path)

    loaded = EditPlan.load(path)
    assert loaded.project == "demo"
    assert len(loaded.clips) == 2
    assert loaded.clips[1].transition == "fade"
    assert loaded.format.height == 1920
    assert loaded.captions.enabled is True


def test_plan_json_is_human_editable(tmp_path: Path):
    plan = EditPlan(project="demo", clips=[Clip(src="a.mp4", start=0.0, end=1.0)], output="out.mp4")
    path = tmp_path / "edit_plan.json"
    plan.save(path)

    data = json.loads(path.read_text())
    assert data["project"] == "demo"
    assert data["clips"][0]["src"] == "a.mp4"
