"""영상 클립에서 프레임을 뽑아 한 장짜리 검수 시트를 만든다. 돈이 들지 않는다. FFmpeg가 필요하다.
Pillow가 있으면 칸마다 시간(초)을 찍는다 (pip install pillow).

예시:
  python clip_sheet.py <프로젝트>/04_영상클립/S4_a.mp4              # 1초에 2장
  python clip_sheet.py <프로젝트>/04_영상클립/S6_a.mp4 --fps 6      # 변형이 잦은 컷은 촘촘히
  python clip_sheet.py <프로젝트>/04_영상클립/*.mp4                  # 여러 개를 한 번에

결과: 같은 폴더의 sheets/<클립이름>.jpg
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common as c  # noqa: E402
from contact_sheet import font  # noqa: E402


def duration_of(path):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True,
    )
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def sheet_with_pillow(frames, fps, cols, out):
    from PIL import Image, ImageDraw

    imgs = [Image.open(f).convert("RGB") for f in frames]
    w, h = imgs[0].size
    pad = 4
    rows = (len(imgs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w + (cols + 1) * pad, rows * h + (rows + 1) * pad), (0, 0, 0))
    d = ImageDraw.Draw(sheet)
    f = font(max(14, w // 14))
    for i, im in enumerate(imgs):
        x = pad + (i % cols) * (w + pad)
        y = pad + (i // cols) * (h + pad)
        sheet.paste(im, (x, y))
        label = f"{i / fps:.2f}s"
        tw = d.textlength(label, font=f)
        d.rectangle([x + 4, y + 4, x + 12 + tw, y + 10 + f.size], fill=(0, 0, 0))
        d.text((x + 8, y + 6), label, font=f, fill=(255, 255, 255))
    sheet.save(out, quality=88)


def main():
    c.setup_console()
    ap = argparse.ArgumentParser(description="클립 검수 시트")
    ap.add_argument("clips", nargs="+")
    ap.add_argument("--fps", type=float, default=2, help="1초에 몇 장 뽑을지 (기본 2)")
    ap.add_argument("--cols", type=int, default=6)
    ap.add_argument("--width", type=int, default=320, help="칸 하나의 가로 픽셀")
    args = ap.parse_args()
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        c.die("FFmpeg가 없습니다. macOS: brew install ffmpeg / Windows: winget install Gyan.FFmpeg")
    try:
        import PIL  # noqa: F401
        have_pil = True
    except ImportError:
        have_pil = False
        print("Pillow가 없어 시간 표시 없이 만듭니다 (pip install pillow).")

    for clip in args.clips:
        clip = Path(clip)
        if not clip.is_file():
            print(f"건너뜀 (파일 없음): {clip}")
            continue
        dur = duration_of(clip)
        out = clip.parent / "sheets" / f"{clip.stem}.jpg"
        out.parent.mkdir(parents=True, exist_ok=True)
        vf = f"fps={args.fps},scale={args.width}:-2"
        if have_pil:
            tmp = Path(tempfile.mkdtemp())
            r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(clip), "-vf", vf, "-q:v", "3",
                                str(tmp / "%04d.jpg")], capture_output=True, text=True)
            frames = sorted(tmp.glob("*.jpg"))
            if r.returncode != 0 or not frames:
                print(f"실패: {clip}\n{r.stderr[-800:]}")
                shutil.rmtree(tmp, ignore_errors=True)
                continue
            sheet_with_pillow(frames, args.fps, args.cols, out)
            n = len(frames)
            shutil.rmtree(tmp, ignore_errors=True)
        else:
            n = max(1, int(dur * args.fps + 0.999))
            rows = (n + args.cols - 1) // args.cols
            r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(clip), "-vf",
                                f"{vf},tile={args.cols}x{rows}:padding=4:margin=4", "-frames:v", "1", "-q:v", "3", str(out)],
                               capture_output=True, text=True)
            if r.returncode != 0:
                print(f"실패: {clip}\n{r.stderr[-800:]}")
                continue
        print(f"저장했습니다: {out}  ({dur:.2f}초, {n}칸)")


if __name__ == "__main__":
    main()
