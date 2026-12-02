import json
import sys
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from preview_manifest import SILENCE, build_preview, estimate_seconds, write_silence  # noqa: E402

SCRIPT = {
    "scenes": [
        {"id": "a", "lines": [{"text": "あいうえおかきくけこ"}, {"text": "短い"}]},
        {"id": "b", "lines": [{"text": "さしすせそ", "say": "読みは別"}]},
    ]
}


def test_seconds_are_chars_times_ratio_with_floor():
    m = build_preview(SCRIPT, ratio=0.2, folder="voice_preview")
    a = m["scenes"][0]["lines"]
    assert a[0] == {"file": f"voice_preview/{SILENCE}", "text": "あいうえおかきくけこ", "seconds": 2.0}
    # 2字 × 0.2 = 0.4 秒は短すぎるので 1 秒にそろえる
    assert a[1]["seconds"] == 1.0
    # 字幕（text）の字数で数える（say ではない）
    assert m["scenes"][1]["lines"][0]["seconds"] == 1.0


def test_existing_manifest_keeps_real_seconds_for_unchanged_lines():
    old = {"scenes": [{"id": "a", "lines": [{"file": "voice/a_0.wav", "text": "あいうえおかきくけこ", "seconds": 3.21}]}]}
    m = build_preview(SCRIPT, ratio=0.2, folder="voice_preview", existing=old)
    first = m["scenes"][0]["lines"][0]
    assert first == {"file": "voice/a_0.wav", "text": "あいうえおかきくけこ", "seconds": 3.21}
    # 文が変わった・増えたところは仮の秒数
    assert m["scenes"][0]["lines"][1]["file"].startswith("voice_preview/")


def test_estimate_seconds_follows_theme_timing():
    m = {"scenes": [{"id": "a", "lines": [{"seconds": 2.0}, {"seconds": 1.0}]}]}
    # theme.ts: 0.5 + 2.0 + 0.35 + 1.0 + 0.8 = 4.65 秒 → 140 フレーム、最後の余白 1.5 秒
    assert abs(estimate_seconds(m) - (140 / 30 + 1.5)) < 1e-9


def test_write_silence_makes_short_silent_wav(tmp_path):
    p = write_silence(tmp_path / "voice_preview")
    with wave.open(str(p)) as w:
        assert w.getnframes() > 0
        data = w.readframes(w.getnframes())
    assert set(data) == {0}


def test_manifest_is_json_serializable():
    json.dumps(build_preview(SCRIPT, ratio=0.18, folder="voice_preview"))
