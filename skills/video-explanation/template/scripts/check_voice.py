# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "faster-whisper==1.2.1",
#   "ctranslate2==4.9.3",
#   "pyopenjtalk-plus==0.4.1.post10",
#   "numpy",
# ]
# ///
"""作った読み上げ音声を手元の Whisper で聞き直し、台本の字幕と突き合わせる。

VOICEVOX の読み誤り（漢字の読み、英字の語、数字）を、書き出しの前に見つけるための点検。
文ごとに音声を faster-whisper（CPU、int8）で書き起こし、字幕と聞き取りの両方を pyopenjtalk で
カタカナの読みに直して比べる。漢字の書き分け（「文」と「分」など）は違いに数えない。
読みの違う字の割合（字の違い率）が --threshold 以上の文を「要確認」にする。

音声も台本も外部に送らない。初回だけ Whisper のモデルを Hugging Face から取得する（取得のみ）。

使い方（uv が依存を用意する。グローバルには入れない）:
  uv run scripts/check_voice.py <台本.json> <音声の一覧.json> [--out out/voicecheck]
  uv run scripts/check_voice.py scripts/narration.json src/voice-manifest.json
  uv run scripts/check_voice.py scripts/narration.json src/voice-manifest.json --only s05c --model medium

出力: <out>/report.md（人が読む表）と <out>/report.json（エージェントが読む結果）。
要確認の文が1件でもあれば終了コード 1 を返す。
"""

import argparse
import difflib
import hashlib
import json
import os
import re
import sys
import time
import unicodedata
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gen_voice import DEFAULT_READINGS, load_readings, merge_readings, to_say  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SAMPLE_RATE = 16000
KATAKANA = re.compile(r"[ァ-ヶー]")
E_ROW = set("エケゲセゼテデネヘベペメレヱェ")
O_ROW = set("オコゴソゾトドノホボポモヨロヲォョ")
READABLE = re.compile(r"[A-Za-z0-9\u4e00-\u9fff々]")  # 読み替え表で直せる語（英字・数字・漢字）
FOLD = str.maketrans({"ヲ": "オ", "ヂ": "ジ", "ヅ": "ズ", "ヮ": "ワ", "ヱ": "エ", "ヰ": "イ"})


# ---- 読みにそろえる ----------------------------------------------------------


def words_of(text: str) -> list[tuple[str, str]]:
    """文を (表記, カタカナの読み) の語の並びにする。数字・助数詞・英字の読みは OpenJTalk に任せる。"""
    import pyopenjtalk

    out = []
    for w in pyopenjtalk.run_frontend(text):
        surface = unicodedata.normalize("NFKC", w["string"])
        out.append((surface, "".join(KATAKANA.findall(w["pron"]))))
    return out


def fold(words: list[tuple[str, str]]) -> tuple[str, list[int]]:
    """読みを比べる形にする。長音（ー、エ段のイ、オ段のウ）と同じ音のかなをそろえる。

    返り値は比べる文字列と、各文字がどの語から来たか（語の番号）の並び。
    """
    chars, owner = [], []
    prev = ""
    for i, (_, pron) in enumerate(words):
        for c in pron.translate(FOLD):
            if c == "ー" or (c == "イ" and prev in E_ROW) or (c == "ウ" and prev in O_ROW):
                continue
            chars.append(c)
            owner.append(i)
            prev = c
    return "".join(chars), owner


def edit_distance(a: str, b: str) -> int:
    row = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        prev, row[0] = row[0], i
        for j, cb in enumerate(b, 1):
            prev, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, prev + (ca != cb))
    return row[-1]


def word_span(owner: list[int], i1: int, i2: int) -> tuple[int, int]:
    """読みの区間 [i1, i2) にかかる語の番号の範囲（終わりを含まない）。挿入（空の区間）は前後の語にする。"""
    if not owner:
        return (0, 0)
    if i1 == i2:
        lo, hi = owner[max(i1 - 1, 0)], owner[min(i1, len(owner) - 1)]
    else:
        lo, hi = owner[i1], owner[i2 - 1]
    return (min(lo, hi), max(lo, hi) + 1)


def merge_spans(spans: list[tuple[tuple[int, int], tuple[int, int]]]) -> list[tuple[tuple[int, int], tuple[int, int]]]:
    """同じ語にかかる違いを1つにまとめる（英字の語は読みの違いが何か所にも分かれるため）。"""
    merged: list[tuple[tuple[int, int], tuple[int, int]]] = []
    for e, h in spans:
        if merged and (e[0] < merged[-1][0][1] or h[0] < merged[-1][1][1]):
            (pe, ph) = merged[-1]
            merged[-1] = ((min(pe[0], e[0]), max(pe[1], e[1])), (min(ph[0], h[0]), max(ph[1], h[1])))
        else:
            merged.append((e, h))
    return merged


def join(words: list[tuple[str, str]], span: tuple[int, int], k: int) -> str:
    return "".join(w[k] for w in words[span[0] : span[1]])


def compare(expected_text: str, heard_text: str) -> dict:
    ew, hw = words_of(expected_text), words_of(heard_text)
    e, eo = fold(ew)
    h, ho = fold(hw)
    spans = [
        (word_span(eo, i1, i2), word_span(ho, j1, j2))
        for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, e, h, autojunk=False).get_opcodes()
        if tag != "equal"
    ]
    diffs = [
        {
            "words": join(ew, es, 0),
            "expected": join(ew, es, 1),
            "heard_words": join(hw, hs, 0),
            "heard": join(hw, hs, 1),
        }
        for es, hs in merge_spans(spans)
    ]
    return {
        "cer": round(edit_distance(e, h) / max(len(e), 1), 3),
        "expected_kana": "".join(w[1] for w in ew),
        "heard_kana": "".join(w[1] for w in hw),
        "diffs": diffs,
    }


# ---- 聞き取り ----------------------------------------------------------------


def load_wav(path: Path):
    """wav を 16kHz・モノラルの float32 にする（PyAV を通さない。版の違いで読めなくなったため）。"""
    import numpy as np

    with wave.open(str(path)) as w:
        sr, ch = w.getframerate(), w.getnchannels()
        if w.getsampwidth() != 2:
            raise ValueError(f"{path}: 16bit の wav だけを受け付けます")
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    if ch > 1:
        x = x.reshape(-1, ch).mean(axis=1)
    if sr == SAMPLE_RATE or x.size == 0:
        return x
    n = round(x.size * SAMPLE_RATE / sr)
    spec = np.fft.rfft(x)[: n // 2 + 1]  # 8kHz より上を落としてから長さを変える
    return (np.fft.irfft(spec, n) * (n / x.size)).astype(np.float32)


def file_key(model: str, path: Path) -> str:
    return model + "|" + hashlib.sha1(path.read_bytes()).hexdigest()


class Listener:
    """faster-whisper のモデルを最初に使うときだけ読み込む（全部が聞き取り済みなら読み込まない）。"""

    def __init__(self, args):
        self.args = args
        self.model = None

    def __call__(self, path: Path) -> str:
        if self.model is None:
            from faster_whisper import WhisperModel

            t = time.time()
            self.model = WhisperModel(
                self.args.model,
                device="cpu",
                compute_type=self.args.compute_type,
                cpu_threads=self.args.threads,
            )
            print(f"モデル {self.args.model} を読み込みました（{time.time() - t:.1f} 秒）", file=sys.stderr)
        segments, _ = self.model.transcribe(
            load_wav(path),
            language="ja",
            beam_size=self.args.beam,
            temperature=0.0,
            condition_on_previous_text=False,
            without_timestamps=True,
            vad_filter=False,
        )
        return "".join(s.text for s in segments).strip()


# ---- 台本と音声の一覧 ----------------------------------------------------------


def collect(script: dict, manifest: dict, readings, only: set[str]) -> list[dict]:
    """音声の一覧の各文に、台本の字幕と読み（say）を対応させる。"""
    lines_by_scene = {sc["id"]: sc["lines"] for sc in script["scenes"]}
    clips = []
    for sc in manifest["scenes"]:
        if only and sc["id"] not in only:
            continue
        src = lines_by_scene.get(sc["id"], [])
        for i, ln in enumerate(sc["lines"]):
            s = src[i] if i < len(src) else {"text": ln["text"]}
            clips.append(
                {
                    "id": f"{sc['id']}_{i}",
                    "file": ln["file"],
                    "seconds": ln.get("seconds", 0),
                    "text": s["text"],
                    "say": s.get("say") or to_say(s["text"], readings),
                }
            )
    return clips


def judge(clip: dict, heard: str, threshold: float) -> dict:
    """字幕の読みと、VOICEVOX に渡した読み（say）の近い方と比べる。"""
    best = compare(clip["text"], heard)
    if clip["say"] != clip["text"]:
        by_say = compare(clip["say"], heard)
        if by_say["cer"] < best["cer"]:
            best = by_say
    return {**clip, "heard": heard, **best, "flagged": best["cer"] >= threshold}


# ---- 報告 --------------------------------------------------------------------


def suggestions(results: list[dict]) -> list[dict]:
    """要確認の文の違いから、読み替え表に足す語の候補を集める（そのまま足さず、正しい読みを決めてから）。"""
    found: dict[str, dict] = {}
    for r in results:
        if not r["flagged"]:
            continue
        for d in r["diffs"]:
            word = d["words"].strip("、。,. ")
            if not READABLE.search(word) or not d["expected"]:
                continue  # かなだけの語は読みの誤りではなく、文の違い（音声が古いなど）
            item = found.setdefault(word, {"word": word, "dictionary": d["expected"], "heard": d["heard"], "clips": []})
            if r["id"] not in item["clips"]:
                item["clips"].append(r["id"])
    return list(found.values())


def show_diff(d: dict) -> str:
    return f"「{d['words']}」{d['expected'] or '（なし）'} → 「{d['heard_words']}」{d['heard'] or '（なし）'}"


def write_report(out: Path, results: list[dict], meta: dict) -> None:
    out.mkdir(parents=True, exist_ok=True)
    sugg = suggestions(results)
    flagged = [r for r in results if r["flagged"]]
    minor = [r for r in results if not r["flagged"] and r["diffs"]]
    (out / "report.json").write_text(
        json.dumps({**meta, "clips": results, "suggestions": sugg}, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    md = [
        "# 読み上げの聞き直し",
        "",
        (
            f"モデル {meta['model']}（{meta['compute_type']}、{meta['threads']} スレッド）。"
            f"文 {len(results)} 件、音声 {meta['audio_seconds']:.1f} 秒、聞き取り {meta['listen_seconds']:.1f} 秒"
            f"（モデルの読み込みを含む。新しく聞いた文 {meta['transcribed']} 件）。"
        ),
        f"字の違い率が {meta['threshold']} 以上の文を要確認とした。要確認 {len(flagged)} 件、小さな違い {len(minor)} 件。",
        "",
        (
            "字の違い率は、字幕（または say）の読みと聞き取りの読みをカタカナにそろえて比べた値。"
            "Whisper の聞き違いも混ざるので、要確認の文は音声を聞くか、大きいモデルで聞き直して確かめる。"
        ),
        "",
    ]
    for title, rows in (("要確認", flagged), ("小さな違い", minor)):
        if not rows:
            continue
        md += [
            f"## {title}",
            "",
            "| 文 | 違い率 | 字幕 | 聞き取り | 違い（語 期待 → 聞こえた） |",
            "|---|---|---|---|---|",
        ]
        for r in rows:
            diffs = "<br>".join(show_diff(d) for d in r["diffs"])
            md.append(f"| {r['id']} | {r['cer']:.2f} | {r['text']} | {r['heard']} | {diffs} |")
        md.append("")
    if sugg:
        md += [
            "## 読み替え表の候補",
            "",
            (
                "正しい読みを決めてから `[語, 読み]` を `scripts/readings.json`（その動画だけなら台本の `readings`、"
                "その文だけなら `say`）に足し、`gen_voice.py` をやり直す。聞こえた読みが正しければ、足さなくてよい。"
                "数字や別の語に聞こえたときは、音声が台本より古くないかを先に確かめる。"
            ),
            "",
            "| 語 | 辞書の読み | 聞こえた読み | 文 |",
            "|---|---|---|---|",
        ]
        md += [
            f"| {s['word']} | {s['dictionary']} | {s['heard'] or '（なし）'} | {', '.join(s['clips'])} |" for s in sugg
        ]
        md.append("")
    (out / "report.md").write_text("\n".join(md), encoding="utf-8")


# ---- 入口 --------------------------------------------------------------------


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("script", help="台本 JSON（ひな形からの相対パス）")
    ap.add_argument("manifest", help="gen_voice.py が書いた音声の一覧")
    ap.add_argument("--out", default="out/voicecheck", help="報告を書くフォルダ（既定 out/voicecheck）")
    ap.add_argument("--model", default="small", help="Whisper のモデル名か、手元のモデルのフォルダ（既定 small）")
    ap.add_argument("--compute-type", default="int8", help="CTranslate2 の計算の型（既定 int8）")
    ap.add_argument("--threads", type=int, default=os.cpu_count() or 4, help="CPU のスレッド数")
    ap.add_argument("--beam", type=int, default=5, help="ビームの幅（既定 5）")
    ap.add_argument("--threshold", type=float, default=0.08, help="要確認にする字の違い率（既定 0.08）")
    ap.add_argument("--only", default="", help="場面の id をカンマ区切りで（その場面の文だけ聞く）")
    ap.add_argument("--readings", default=str(DEFAULT_READINGS))
    return ap.parse_args()


def main() -> None:
    args = parse_args()
    try:
        import faster_whisper  # noqa: F401
        import pyopenjtalk  # noqa: F401
    except ImportError:
        sys.exit("faster-whisper と pyopenjtalk-plus が要ります。uv run scripts/check_voice.py ... で実行してください")
    script = json.loads((ROOT / args.script).read_text(encoding="utf-8"))
    manifest = json.loads((ROOT / args.manifest).read_text(encoding="utf-8"))
    readings = merge_readings(load_readings(Path(args.readings)), script.get("readings"))
    only = {s for s in args.only.split(",") if s}
    clips = collect(script, manifest, readings, only)
    if not clips:
        sys.exit("聞き直す文がありません（--only の id か、音声の一覧を確かめてください）")

    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    cache_path = out / "_cache.json"  # 音声が同じなら聞き直さない（台本を少し直したときに速い）
    cache = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {}
    listen = Listener(args)
    started, transcribed, results = time.time(), 0, []
    for clip in clips:
        path = ROOT / "public" / clip["file"]
        key = file_key(args.model, path)
        if key not in cache:
            cache[key] = listen(path)
            transcribed += 1
            cache_path.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
        r = judge(clip, cache[key], args.threshold)
        results.append(r)
        mark = "要確認" if r["flagged"] else ("違いあり" if r["diffs"] else "OK")
        print(f"{r['id']}  {r['cer']:.2f}  {mark}  {r['heard']}")

    meta = {
        "model": args.model,
        "compute_type": args.compute_type,
        "threads": args.threads,
        "threshold": args.threshold,
        "audio_seconds": round(sum(c["seconds"] for c in clips), 1),
        "listen_seconds": round(time.time() - started, 1),
        "transcribed": transcribed,
    }
    write_report(out, results, meta)
    flagged = sum(r["flagged"] for r in results)
    print(f"要確認 {flagged} 件 / {len(results)} 件。報告: {out / 'report.md'}")
    sys.exit(1 if flagged else 0)


if __name__ == "__main__":
    main()
