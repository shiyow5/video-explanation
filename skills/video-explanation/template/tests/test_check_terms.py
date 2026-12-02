import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from check_script import check  # noqa: E402
from check_terms import audit_terms, audit_markdown, unregistered_words  # noqa: E402

READINGS = [("LLM", "エルエルエム")]


def scene(sid, lines, **over):
    sc = {
        "id": sid,
        "stage": 1,
        "asof": "2025-04",
        "kind": "bullets",
        "title": "例",
        "source": "2025年4月の資料",
        "items": [{"t": "項目", "l": 0}],
        "lines": [{"text": t} for t in lines],
    }
    sc.update(over)
    return sc


def script(*scenes, **over):
    s = {
        "speaker": 3,
        "speedScale": 1.1,
        "stages": ["段階1", "段階2"],
        "glossary": {"短縮率": "減った時間を、以前の時間で割った値"},
        "scenes": list(scenes),
    }
    s.update(over)
    return s


def errors(issues):
    return [i for i in issues if i.level == "error"]


def warns(issues):
    return [i for i in issues if i.level == "warn"]


# ---------- 言い換えの札（remind）


def test_remind_after_explanation_is_fine():
    a = scene("a", ["短縮率、つまり減った時間を以前の時間で割った値を使います。"], terms=["短縮率"])
    b = scene("b", ["時間は半分になりました。"], remind=["短縮率：減った時間 ÷ 以前の時間"])
    issues = check(script(a, b), READINGS)
    assert errors(issues) == [] and warns(issues) == []


def test_remind_before_explanation_is_error():
    a = scene("a", ["時間は半分になりました。"], remind=["短縮率：減った時間 ÷ 以前の時間"])
    b = scene("b", ["短縮率、つまり減った時間を以前の時間で割った値です。"], terms=["短縮率"])
    assert any("短縮率" in i.message for i in errors(check(script(a, b), READINGS)))


def test_too_many_or_long_reminds_warn():
    a = scene("a", ["短縮率、つまり減った時間を以前の時間で割った値です。"], terms=["短縮率"])
    b = scene("b", ["次へ進みます。"], remind=["短縮率：a", "b", "c"])
    c = scene("c", ["次へ進みます。"], remind=["短縮率：" + "長い説明" * 10])
    msgs = " / ".join(i.message for i in warns(check(script(a, b, c), READINGS)))
    assert "2つまで" in msgs
    assert "字まで" in msgs


def test_remind_must_be_list_of_strings():
    a = scene("a", ["次へ進みます。"], remind="短縮率")
    assert any("remind" in i.message for i in errors(check(script(a), READINGS)))


# ---------- 説明の順序


def test_term_shown_in_item_before_spoken_explanation_warns():
    # 項目（l=0）で先に「短縮率」を見せ、読み上げで説明するのは2文目
    a = scene(
        "a",
        ["まず結果を見ます。", "短縮率、つまり減った時間を以前の時間で割った値です。"],
        terms=["短縮率"],
        items=[{"t": "短縮率 58%", "l": 0}],
    )
    assert any("説明より先" in i.message for i in warns(check(script(a), READINGS)))


def test_term_in_terms_but_never_spoken_warns():
    a = scene("a", ["結果を見ます。"], terms=["短縮率"], items=[{"t": "短縮率", "l": 0}])
    assert any("読み上げ" in i.message for i in warns(check(script(a), READINGS)))


# ---------- 用語の総点検の表


def test_audit_rows_report_first_use_explanation_and_reminds():
    a = scene("a", ["表を見ます。"], items=[{"t": "短縮率の表", "l": 0}])
    b = scene("b", ["短縮率、つまり減った時間を以前の時間で割った値です。"], terms=["短縮率"])
    c = scene("c", ["次へ進みます。"], remind=["短縮率：減った時間 ÷ 以前の時間"])
    rows = audit_terms(script(a, b, c))
    row = next(r for r in rows if r["term"] == "短縮率")
    assert row["kind"] == "用語"
    assert row["first"] == "a"
    assert row["explained"] == "b"
    assert row["reminds"] == ["c"]
    assert row["ok"] is False  # 説明より先に使っている


def test_audit_reports_term_never_explained():
    a = scene("a", ["短縮率を使います。"])
    row = next(r for r in audit_terms(script(a)) if r["term"] == "短縮率")
    assert row["explained"] is None and row["ok"] is False


def test_audit_includes_extra_words_and_names():
    names = {"QuickRank": {"what": "検索手法", "desc": "2段階で探す検索手法"}}
    a = scene("a", ["検索手法のQuickRankと、点数pを使います。"], terms=["QuickRank"])
    rows = audit_terms(script(a, names=names), extra=["点数p"])
    kinds = {r["term"]: r["kind"] for r in rows}
    assert kinds["QuickRank"] == "固有名詞"
    assert kinds["点数p"] == "追加"
    extra = next(r for r in rows if r["term"] == "点数p")
    assert extra["first"] == "a" and extra["explained"] is None


def test_unregistered_words_lists_symbols_and_katakana():
    a = scene("a", ["指標のMRRと記号q7を、ベンチマークで測ります。"])
    words = dict(unregistered_words(script(a)))
    assert words["MRR"] == "a"
    assert words["q7"] == "a"
    assert words["ベンチマーク"] == "a"


def test_audit_markdown_has_header_and_rows():
    a = scene("a", ["短縮率、つまり減った時間を以前の時間で割った値です。"], terms=["短縮率"])
    md = audit_markdown(script(a))
    assert "| 語 | 種類 |" in md
    assert "| 短縮率 | 用語 | a | a |" in md
