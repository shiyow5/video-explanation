import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from check_voice import collect, edit_distance, fold, judge, merge_spans, suggestions, word_span  # noqa: E402


def test_fold_drops_long_vowels_and_same_sounds():
    words = [("正解", "セイカイ"), ("率", "リツ"), ("は", "ワ"), ("0", "レー")]
    s, owner = fold(words)
    assert s == "セカイリツワレ"
    assert owner == [0, 0, 0, 1, 1, 2, 3]
    assert fold([("x", "ヲ")])[0] == fold([("x", "オ")])[0]
    assert fold([("x", "コウ")])[0] == fold([("x", "コー")])[0]


def test_fold_keeps_i_after_other_rows():
    assert fold([("会", "カイ")])[0] == "カイ"


def test_edit_distance():
    assert edit_distance("タンゴ", "タンボ") == 1
    assert edit_distance("", "アイ") == 2
    assert edit_distance("アイウ", "アイウ") == 0


def test_word_span_maps_back_to_words():
    words = [("重要な", "ジュウヨウナ"), ("単語", "タンゴ"), ("を", "オ")]
    s, owner = fold(words)
    i = s.index("ゴ")
    assert word_span(owner, i, i + 1) == (1, 2)
    assert word_span(owner, 0, 0) == (0, 1)  # 頭への挿入は最初の語


def test_merge_spans_joins_diffs_in_the_same_word():
    assert merge_spans([((2, 3), (2, 3)), ((2, 3), (3, 5)), ((6, 7), (8, 9))]) == [((2, 3), (2, 5)), ((6, 7), (8, 9))]


def test_collect_uses_say_and_readings():
    script = {"scenes": [{"id": "s1", "lines": [{"text": "GPUを使う"}, {"text": "R²", "say": "アールにじょう"}]}]}
    manifest = {
        "scenes": [
            {
                "id": "s1",
                "lines": [
                    {"file": "voice/s1_0.wav", "text": "GPUを使う", "seconds": 1.5},
                    {"file": "voice/s1_1.wav", "text": "R²", "seconds": 1.0},
                ],
            }
        ]
    }
    clips = collect(script, manifest, [("GPU", "ジーピーユー")], set())
    assert [c["say"] for c in clips] == ["ジーピーユーを使う", "アールにじょう"]
    assert [c["id"] for c in clips] == ["s1_0", "s1_1"]
    assert collect(script, manifest, [], {"s9"}) == []


def test_suggestions_only_from_flagged_clips():
    results = [
        {"id": "a_0", "flagged": True, "diffs": [{"words": "単語", "expected": "タンゴ", "heard": "タンボ"}]},
        {"id": "a_0", "flagged": True, "diffs": [{"words": "ませんでし", "expected": "マセンデシ", "heard": "マシ"}]},
        {"id": "b_0", "flagged": False, "diffs": [{"words": "文", "expected": "ブン", "heard": "フン"}]},
        {"id": "c_0", "flagged": True, "diffs": [{"words": "単語", "expected": "タンゴ", "heard": "タンボ"}]},
    ]
    results.append(
        {"id": "c_0", "flagged": True, "diffs": [{"words": "単語", "expected": "タンゴ", "heard": "タンボ"}]}
    )
    assert suggestions(results) == [
        {"word": "単語", "dictionary": "タンゴ", "heard": "タンボ", "clips": ["a_0", "c_0"]}
    ]


def test_judge_ignores_kanji_spelling_and_numbers():
    pytest.importorskip("pyopenjtalk")
    clip = {
        "id": "s1_0",
        "file": "",
        "seconds": 1,
        "text": "文をベクトルに変えます。",
        "say": "文をベクトルに変えます。",
    }
    assert judge(clip, "分をベクトルに変えます", 0.08)["cer"] == 0
    clip = {
        "id": "s1_1",
        "file": "",
        "seconds": 1,
        "text": "正解率は0.72でした。",
        "say": "正解率はれいてんななにでした。",
    }
    assert not judge(clip, "正解率は0.72でした", 0.08)["flagged"]


def test_judge_flags_a_different_word():
    pytest.importorskip("pyopenjtalk")
    clip = {"id": "s1_0", "file": "", "seconds": 1, "text": "生物学の論文から単語を抜き出しました。", "say": ""}
    clip["say"] = clip["text"]
    r = judge(clip, "なまもの学の論文から単語を抜き出しました", 0.08)
    assert r["flagged"]
    assert r["diffs"][0]["words"].startswith("生物")
    assert r["diffs"][0]["heard_words"].startswith("なまもの")
