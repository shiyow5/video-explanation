"""書き出した動画から、場面ごとに1コマを抜き出し、場面の id を添えた一覧の画像にする。

静止画（motion_check.py）で確かめても、書き出した動画が同じ見た目になっているとは限らない
（音声の一覧の取り違え、古い分割の混入、フォントの読み込み待ちの漏れなど）。
書き出したあとで、新しい場面と直した場面は全部、ほかも数か所をこれで確かめる。

使い方:
  python3 scripts/frame_sheet.py <動画.mp4> <音声の一覧.json> <出力フォルダ> [--at 0.85] [--only s01,s04]
  --at は場面の中のどこを抜くか（0 が頭、1 が終わり。既定 0.85 で、項目が出そろったあと）。
"""
import argparse
import json
import subprocess
from pathlib import Path

from motion_check import FPS, scene_frames

TILE = (480, 270)


def frame_times(manifest: dict, at: float = 0.85, only: set[str] | None = None) -> list[tuple[str, float]]:
    """各場面の (id, 抜き出す秒)。"""
    out = []
    for sid, start, dur in scene_frames(manifest):
        if only and sid not in only:
            continue
        out.append((sid, (start + dur * at) / FPS))
    return out


def ffmpeg_cmd(video: Path, t: float, out: Path) -> list[str]:
    # -ss を -i の前に置くと、キーフレームから速く探して、そのあと正確な位置まで読む
    return ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1", str(out)]


def labeled_sheet(paths: list[tuple[str, Path]], out: Path, cols: int = 4) -> None:
    from PIL import Image, ImageDraw

    w, h = TILE
    rows = -(-len(paths) // cols)
    img = Image.new("RGB", (cols * w, rows * h), "white")
    draw = ImageDraw.Draw(img)
    for i, (sid, p) in enumerate(paths):
        x, y = (i % cols) * w, (i // cols) * h
        img.paste(Image.open(p).convert("RGB").resize((w, h)), (x, y))
        draw.rectangle([x, y, x + 8 * len(sid) + 10, y + 16], fill="black")
        draw.text((x + 5, y + 2), sid, fill="white")
    img.save(out)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("manifest")
    ap.add_argument("out")
    ap.add_argument("--at", type=float, default=0.85)
    ap.add_argument("--only", help="抜き出す場面の id（カンマ区切り）")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    only = set(args.only.split(",")) if args.only else None
    shots = []
    for sid, t in frame_times(manifest, args.at, only):
        p = out / f"{sid}.png"
        subprocess.run(ffmpeg_cmd(Path(args.video), t, p), check=True)
        shots.append((sid, p))
        print(f"{sid:12s} {t:8.2f} 秒")
    if shots:
        labeled_sheet(shots, out / "_sheet.png")
        print(f"一覧の画像: {out / '_sheet.png'}")


if __name__ == "__main__":
    main()
