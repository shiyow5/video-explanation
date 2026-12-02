"""専門用語と固有名詞の点検と、用語の総点検の表。

決まり:
  専門用語（glossary）と固有名詞（names）は、ふだんの言葉に置き換えずにそのまま使う。
  どちらも、初めて出る場面の terms に入れて、画面の札と読み上げで解説する。
  固有名詞（手法・モデル・データセット・指標などの名前）は、出てくるすべての文で、
  何の名前かを添える（names の what。例「検索手法のBM25」「QuickRankという手法」）。
  見出し（title・label）は短いので、この決まりの対象にしない。
  後の場面で同じ語を使うときは、見出しの近くに短い言い換えの札（remind）を出せる。
  言い換えの札は、説明した場面より後にだけ置く。

check_script.py から check_terms() を呼ぶ。単独で動かすと、用語の総点検の表を作る。

使い方:
  python3 scripts/check_terms.py <台本.json> [--extra <語の一覧.txt>] [--out <表.md>]
  --extra には、glossary・names に入れていない記号や呼び名（1行に1語）を書く。
  表の「通じるか」「式が要るか」「動く図が要るか」の列は、人が埋める。
"""
import argparse
import json
import re
import sys
from pathlib import Path

TERMS_PER_SCENE = 2
DESC_MAX = 40
REMIND_PER_SCENE = 2
REMIND_MAX = 30
# 用語の候補として拾う語（英字・記号の名前と、4字以上のカタカナ語）
CANDIDATE = re.compile(r"[A-Za-z][A-Za-z0-9_\-]*|[ァ-ヴー]{4,}")
SCENE_FIELDS = (
    "title", "label", "period", "note", "question", "reason", "by",
    "source", "axis", "unit", "stamp",
)
ITEM_FIELDS = ("t", "s", "label", "date", "who")


def _sentences(sc: dict) -> list[str]:
    """固有名詞の決まりを当てる文（読み上げの文と、画面の項目の文）。"""
    out = [ln.get("text", "") for ln in sc.get("lines") or []]
    out += [it.get(k, "") for it in sc.get("items") or [] for k in ("t", "s")]
    return [t for t in out if isinstance(t, str) and t]


def _item_texts(it: dict) -> list[str]:
    out = [it.get(f) for f in ITEM_FIELDS] + list(it.get("cells") or [])
    return [t for t in out if isinstance(t, str) and t]


def _reminds(sc: dict) -> list[str]:
    rem = sc.get("remind")
    return [r for r in rem if isinstance(r, str)] if isinstance(rem, list) else []


def all_texts(sc: dict) -> list[str]:
    """場面に出るすべての文字（読み上げ、画面の文字、図の札、表、出典、言い換えの札）。"""
    out = [sc.get(f) for f in SCENE_FIELDS]
    out += list(sc.get("columns") or [])
    out += _reminds(sc)
    for it in sc.get("items") or []:
        out += _item_texts(it)
    out += [ln.get("text") for ln in sc.get("lines") or []]
    return [t for t in out if isinstance(t, str) and t]


def check_remind(sc: dict, sid: str) -> list:
    from check_script import Issue

    rem = sc.get("remind")
    if rem is None:
        return []
    if not isinstance(rem, list) or not all(isinstance(r, str) and r for r in rem):
        return [Issue("error", sid, "remind は文字の並び（[\"記号：短い言い換え\"]）にしてください")]
    issues = []
    if len(rem) > REMIND_PER_SCENE:
        issues.append(Issue("warn", sid, f"言い換えの札が{len(rem)}個あります。1場面{REMIND_PER_SCENE}つまでにしてください"))
    for r in rem:
        if len(r) > REMIND_MAX:
            issues.append(Issue("warn", sid, f"言い換えの札が長すぎます（{REMIND_MAX}字まで）: {r[:20]}…"))
    return issues


def check_order(sc: dict, sid: str, term: str) -> list:
    """説明する場面の中で、読み上げの説明より先に項目で語を見せていないか。"""
    from check_script import Issue

    lines = [ln.get("text") or "" for ln in sc.get("lines") or []]
    spoken = next((i for i, t in enumerate(lines) if term in t), -1)
    if spoken < 0:
        return [Issue("warn", sid, f"「{term}」を読み上げで説明していません。初出の文で一言説明してください（札だけに頼らない）")]
    early = [
        it for it in sc.get("items") or []
        if isinstance(it.get("l"), int) and it["l"] < spoken and any(term in x for x in _item_texts(it))
    ]
    if early:
        return [Issue(
            "warn", sid,
            f"「{term}」を、読み上げの説明より先に項目で見せています（{spoken + 1}文目で説明）。"
            "項目の l を説明の文以降にするか、説明を前に移してください",
        )]
    return []


def check_terms(script: dict, visible_texts) -> list:
    from check_script import Issue

    glossary: dict = script.get("glossary") or {}
    names: dict = script.get("names") or {}
    issues = []
    for term, desc in glossary.items():
        if len(str(desc)) > DESC_MAX:
            issues.append(Issue("warn", "(用語集)", f"「{term}」の説明が{DESC_MAX}字を超えています。札に収まるよう短くしてください"))
    for name, info in names.items():
        if not isinstance(info, dict) or not info.get("what") or not info.get("desc"):
            issues.append(Issue("error", "(固有名詞)", f"names の「{name}」には what（何の名前か）と desc（説明）が必要です"))
        elif len(info["desc"]) > DESC_MAX:
            issues.append(Issue("warn", "(固有名詞)", f"「{name}」の説明が{DESC_MAX}字を超えています。札に収まるよう短くしてください"))
    known = set(glossary) | set(names)
    explained: set[str] = set()
    for sc in script.get("scenes") or []:
        sid = str(sc.get("id", "(id なし)"))
        terms = sc.get("terms") or []
        issues += check_remind(sc, sid)
        for t in terms:
            if t not in known:
                issues.append(Issue("error", sid, f"terms の「{t}」が glossary（用語集）にも names（固有名詞）にもありません"))
        if len(terms) > TERMS_PER_SCENE:
            issues.append(Issue("warn", sid, f"用語の札が{len(terms)}個あります。1場面{TERMS_PER_SCENE}個までにしてください"))
        shown = visible_texts(sc)
        reminds = _reminds(sc)
        for term in sorted(known):
            if term in explained:
                continue
            if term in terms:
                explained.add(term)
                issues += check_order(sc, sid, term)
            elif any(term in x for x in shown):
                issues.append(Issue(
                    "error", sid,
                    f"「{term}」の初出に説明がありません。置き換えずにそのまま使い、この場面の terms に入れて解説してください",
                ))
                explained.add(term)  # 同じ用語のエラーを繰り返さない
            elif any(term in r for r in reminds):
                issues.append(Issue(
                    "error", sid,
                    f"言い換えの札（remind）に「{term}」がありますが、まだ説明していません。札は説明した場面より後に置いてください",
                ))
                explained.add(term)
        for name, info in names.items():
            what = info.get("what") if isinstance(info, dict) else None
            if not what:
                continue
            for s in _sentences(sc):
                if name in s and what not in s:
                    issues.append(Issue(
                        "error", sid,
                        f"「{name}」が何の名前か分からない文があります。「{what}の{name}」のように添えてください: {s[:30]}",
                    ))
    return issues


# ---------- 用語の総点検の表


def audit_terms(script: dict, extra: list[str] | None = None) -> list[dict]:
    """語ごとに、初めて出る場面・説明（terms）の場面・読み上げで説明したか・言い換えの札の場面を調べる。

    ok は「初めて出る場面で説明し、読み上げでも言っている」とき True。
    """
    glossary = script.get("glossary") or {}
    names = script.get("names") or {}
    words = [(w, "用語") for w in glossary] + [(w, "固有名詞") for w in names]
    words += [(w, "追加") for w in extra or [] if w not in glossary and w not in names]
    scenes = script.get("scenes") or []
    rows = []
    for term, kind in words:
        first = explained = None
        spoken = False
        reminds = []
        for sc in scenes:
            sid = str(sc.get("id", "(id なし)"))
            if first is None and any(term in x for x in all_texts(sc)):
                first = sid
            if explained is None and term in (sc.get("terms") or []):
                explained = sid
                spoken = any(term in (ln.get("text") or "") for ln in sc.get("lines") or [])
            if any(term in r for r in _reminds(sc)):
                reminds.append(sid)
        rows.append({
            "term": term,
            "kind": kind,
            "first": first,
            "explained": explained,
            "spoken": spoken,
            "reminds": reminds,
            "ok": first is not None and first == explained and spoken,
        })
    return rows


def unregistered_words(script: dict) -> list[tuple[str, str]]:
    """glossary・names に無い、英字の名前・記号と4字以上のカタカナ語（用語の候補）と、その初出の場面。"""
    known = set(script.get("glossary") or {}) | set(script.get("names") or {})
    found: dict[str, str] = {}
    for sc in script.get("scenes") or []:
        sid = str(sc.get("id", "(id なし)"))
        for text in all_texts(sc):
            for w in CANDIDATE.findall(text):
                if w in found or any(w in k for k in known):
                    continue
                found[w] = sid
    return list(found.items())


def _verdict(r: dict) -> str:
    if r["first"] is None:
        return "台本に出ない"
    if r["explained"] is None:
        return "説明なし"
    if r["first"] != r["explained"]:
        return "説明より先に使用"
    if not r["spoken"]:
        return "読み上げで説明なし"
    return "OK"


def audit_markdown(script: dict, extra: list[str] | None = None) -> str:
    out = ["# 用語の総点検", ""]
    out.append(
        "| 語 | 種類 | 初出の場面 | 説明の場面 | 読み上げで説明 | 言い換えの札 | 判定 "
        "| 通じるか | 式が要るか | 動く図が要るか |"
    )
    out.append("|---|---|---|---|---|---|---|---|---|---|")
    for r in audit_terms(script, extra):
        out.append(
            f"| {r['term']} | {r['kind']} | {r['first'] or '-'} | {r['explained'] or '-'} "
            f"| {'あり' if r['spoken'] else 'なし'} | {'、'.join(r['reminds']) or '-'} | {_verdict(r)} |  |  |  |"
        )
    out += ["", "## glossary・names に無い語（用語の候補）", ""]
    out.append("専門用語・固有名詞・題材だけの記号なら、glossary か names に足すか、--extra で上の表に入れる。")
    out += ["", "| 語 | 初出の場面 |", "|---|---|"]
    out += [f"| {w} | {s} |" for w, s in unregistered_words(script)]
    return "\n".join(out) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("script")
    ap.add_argument("--extra", help="glossary・names に無い記号や呼び名を1行に1つ書いたファイル")
    ap.add_argument("--out", help="表を書き出す Markdown のファイル（無ければ画面に出す）")
    args = ap.parse_args()
    script = json.loads(Path(args.script).read_text(encoding="utf-8"))
    extra = []
    if args.extra:
        extra = [w.strip() for w in Path(args.extra).read_text(encoding="utf-8").splitlines() if w.strip()]
    md = audit_markdown(script, extra)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(md, encoding="utf-8")
        print(f"用語の総点検の表: {args.out}")
    else:
        print(md)
    rows = audit_terms(script, extra)
    bad = sum(not r["ok"] for r in rows)
    print(f"{len(rows)} 語のうち、判定が OK でない語 {bad} 件", file=sys.stderr)


if __name__ == "__main__":
    main()
