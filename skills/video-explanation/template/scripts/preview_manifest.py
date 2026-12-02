"""音声を作る前に、仮の秒数と無音の音声で「音声の一覧」を作る。

字幕の字数 × 1字あたりの秒数（--ratio）を各文の仮の秒数にし、どの文も同じ無音の wav を鳴らす。
これで音声エンジンを待たずに、新しい場面の静止画（motion_check.py）と動画の長さの見込みを出せる。
--existing に前の版の音声の一覧を渡すと、文が変わっていないところは本物の秒数と音声を使う。

1字あたりの秒数は、前に作った動画の「音声の合計秒数 ÷ 字幕の字数」から決める（実績はおよそ 0.17〜0.19）。

使い方:
  python3 scripts/preview_manifest.py <台本.json> <出力の一覧.json> [--ratio 0.18] [--existing <前の一覧.json>]
  python3 scripts/preview_manifest.py --clean        # 無音の音声のフォルダを消す（書き出しの前に必ず）

仮の一覧は gen_voice.py が同じ場所に本物を書くと上書きされる。無音のフォルダ public/voice_preview は
書き出しの前に --clean で消す（残すと、本物の音声の代わりに無音が入るおそれがある）。
"""
import argparse
import json
import math
import shutil
import sys
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FOLDER = "voice_preview"
SILENCE = "silence.wav"
MIN_SECONDS = 1.0
# src/theme.ts と同じ値（変えたら両方を直す）
FPS = 30
PAD_START = 0.5
GAP = 0.35
PAD_END = 0.8
TAIL_SECONDS = 1.5


def build_preview(script: dict, ratio: float, folder: str = FOLDER, existing: dict | None = None) -> dict:
    """台本から仮の音声の一覧を作る。existing の中で id と字幕が同じ文は、その秒数と音声を使う。"""
    old: dict[tuple[str, str], dict] = {}
    for sc in (existing or {}).get("scenes", []):
        for ln in sc.get("lines", []):
            old[(sc["id"], ln["text"])] = ln
    scenes = []
    for sc in script.get("scenes") or []:
        lines = []
        for ln in sc.get("lines") or []:
            text = ln["text"]
            hit = old.get((sc["id"], text))
            if hit:
                lines.append({"file": hit["file"], "text": text, "seconds": hit["seconds"]})
                continue
            sec = max(MIN_SECONDS, round(len(text) * ratio, 3))
            lines.append({"file": f"{folder}/{SILENCE}", "text": text, "seconds": sec})
        scenes.append({"id": sc["id"], "lines": lines})
    return {"scenes": scenes}


def estimate_seconds(manifest: dict) -> float:
    """動画の長さの見込み（秒）。theme.ts の buildTimings・totalFrames と同じ計算。"""
    frames = 0
    for sc in manifest["scenes"]:
        t = PAD_START + sum(ln["seconds"] + GAP for ln in sc["lines"])
        frames += math.ceil((t - GAP + PAD_END) * FPS)
    return frames / FPS + TAIL_SECONDS


def write_silence(folder: Path, seconds: float = 0.5, rate: int = 24000) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / SILENCE
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(b"\x00\x00" * int(rate * seconds))
    return path


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("script", nargs="?")
    ap.add_argument("manifest", nargs="?")
    ap.add_argument("--ratio", type=float, default=0.18, help="字幕1字あたりの秒数（既定 0.18）")
    ap.add_argument("--existing", help="前の版の音声の一覧（変わっていない文は本物の秒数を使う）")
    ap.add_argument("--clean", action="store_true", help="public/voice_preview を消して終わる")
    args = ap.parse_args()
    folder = ROOT / "public" / FOLDER
    if args.clean:
        shutil.rmtree(folder, ignore_errors=True)
        print(f"消しました: {folder}")
        return
    if not (args.script and args.manifest):
        ap.error("台本と出力の一覧を指定してください")
    script = json.loads(Path(args.script).read_text(encoding="utf-8"))
    existing = None
    if args.existing:
        existing = json.loads(Path(args.existing).read_text(encoding="utf-8"))
    m = build_preview(script, args.ratio, FOLDER, existing)
    write_silence(folder)
    out = Path(args.manifest)
    out.write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding="utf-8")
    chars = sum(len(ln["text"]) for sc in m["scenes"] for ln in sc["lines"])
    sec = estimate_seconds(m)
    print(f"仮の音声の一覧: {out}（{len(m['scenes'])} 場面、字幕 {chars} 字、動画の見込み {sec / 60:.1f} 分）")
    print("書き出しの前に、gen_voice.py で本物の音声を作り、--clean で public/voice_preview を消すこと", file=sys.stderr)


if __name__ == "__main__":
    main()
