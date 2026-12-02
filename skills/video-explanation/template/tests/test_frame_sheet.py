import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from frame_sheet import ffmpeg_cmd, frame_times, labeled_sheet  # noqa: E402

MANIFEST = {
    "scenes": [
        {"id": "a", "lines": [{"seconds": 2.0}, {"seconds": 1.0}]},  # 0〜140 フレーム
        {"id": "b", "lines": [{"seconds": 1.0}]},  # 140〜209 フレーム
    ]
}


def test_frame_times_pick_point_inside_each_scene():
    times = frame_times(MANIFEST, at=0.5)
    assert [sid for sid, _ in times] == ["a", "b"]
    assert abs(times[0][1] - 70 / 30) < 1e-9
    assert abs(times[1][1] - (140 + 34.5) / 30) < 1e-9


def test_frame_times_only_filters_scenes():
    assert [sid for sid, _ in frame_times(MANIFEST, at=0.9, only={"b"})] == ["b"]


def test_ffmpeg_cmd_seeks_before_input_and_takes_one_frame():
    cmd = ffmpeg_cmd(Path("v.mp4"), 12.3456, Path("o.png"))
    assert cmd[:2] == ["ffmpeg", "-y"]
    assert cmd[cmd.index("-ss") + 1] == "12.346"
    assert cmd.index("-ss") < cmd.index("-i")
    assert cmd[cmd.index("-frames:v") + 1] == "1"
    assert cmd[-1] == "o.png"


def test_labeled_sheet_tiles_images(tmp_path):
    from PIL import Image

    paths = []
    for i in range(5):
        p = tmp_path / f"{i}.png"
        Image.new("RGB", (192, 108), (i * 40, 0, 0)).save(p)
        paths.append((f"s{i}", p))
    out = tmp_path / "sheet.png"
    labeled_sheet(paths, out, cols=4)
    img = Image.open(out)
    assert img.size == (4 * 480, 2 * 270)
