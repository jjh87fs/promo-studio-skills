"""키프레임 콘티 시트를 만든다. 돈이 들지 않는다. Pillow가 필요하다 (pip install pillow).

shots.json 형식 (02_기획/shots.json, 기획 단계에서 만든다):
[
  {"id": "S1", "keyframes": ["K1"], "start": 0.0, "end": 2.2, "desc": "고양이 5마리의 행진"},
  {"id": "S4", "keyframes": ["K4", "K5"], "start": 6.2, "end": 9.2, "desc": "웅크렸다가 점프, 털실 뭉치를 친다"}
]

예시:
  python contact_sheet.py --project <프로젝트> --cols 3
  -> <프로젝트>/02_기획/콘티시트.jpg

키프레임 파일은 <프로젝트>/03_키프레임/<K번호>.png (또는 .jpg)에서 찾는다.
"""
import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common as c  # noqa: E402

FONT_CANDIDATES = [
    "/System/Library/Fonts/AppleSDGothicNeo.ttc",
    "/System/Library/Fonts/Supplemental/AppleGothic.ttf",
    "C:/Windows/Fonts/malgunbd.ttf",
    "C:/Windows/Fonts/malgun.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
]


def font(size):
    from PIL import ImageFont

    for f in FONT_CANDIDATES:
        if Path(f).is_file():
            try:
                return ImageFont.truetype(f, size)
            except Exception:
                continue
    return ImageFont.load_default()


def find_image(folder, name):
    for ext in (".png", ".jpg", ".jpeg", ".webp"):
        p = folder / f"{name}{ext}"
        if p.is_file():
            return p
    return None


def main():
    c.setup_console()
    ap = argparse.ArgumentParser(description="키프레임 콘티 시트")
    ap.add_argument("--project", required=True, help="프로젝트 폴더")
    ap.add_argument("--shots", help="샷 목록 JSON (기본: <프로젝트>/02_기획/shots.json)")
    ap.add_argument("--cols", type=int, default=3)
    ap.add_argument("--width", type=int, default=640, help="칸 하나의 가로 픽셀")
    ap.add_argument("--out", help="저장 경로 (기본: <프로젝트>/02_기획/콘티시트.jpg)")
    args = ap.parse_args()

    try:
        from PIL import Image, ImageDraw
    except ImportError:
        c.die("Pillow가 없습니다. 'pip install pillow'로 설치해 주세요.")

    proj = Path(args.project)
    shots_file = Path(args.shots) if args.shots else proj / "02_기획" / "shots.json"
    if not shots_file.is_file():
        c.die(f"샷 목록이 없습니다: {shots_file}")
    shots = json.loads(shots_file.read_text(encoding="utf-8"))
    kdir = proj / "03_키프레임"

    cells = []  # (이미지 경로, 위 줄, 아래 줄)
    for s in shots:
        kfs = s.get("keyframes") or []
        for i, k in enumerate(kfs):
            img = find_image(kdir, k)
            where = ""
            if len(kfs) > 1:
                where = " 시작" if i == 0 else (" 끝" if i == len(kfs) - 1 else " 중간")
            t = ""
            if "start" in s and "end" in s:
                t = f"  {s['start']:.1f}–{s['end']:.1f}초"
            cells.append((img, f"{k}  {s['id']}{where}{t}", s.get("desc", "")))
    if not cells:
        c.die("샷 목록에 keyframes가 없습니다.")

    W = args.width
    sample = next((Image.open(x[0]) for x in cells if x[0]), None)
    ratio = (sample.height / sample.width) if sample else 9 / 16
    H = int(W * ratio)
    P, T = 20, 84
    cols = max(1, args.cols)
    rows = (len(cells) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * W + (cols + 1) * P, rows * (H + T) + P), (246, 245, 242))
    d = ImageDraw.Draw(sheet)
    f1, f2 = font(max(16, W // 30)), font(max(18, W // 26))
    missing = []
    for i, (img, top, desc) in enumerate(cells):
        x = P + (i % cols) * (W + P)
        y = P + (i // cols) * (H + T)
        if img:
            sheet.paste(Image.open(img).convert("RGB").resize((W, H), Image.LANCZOS), (x, y))
        else:
            d.rectangle([x, y, x + W, y + H], fill=(220, 220, 220))
            d.text((x + 12, y + 12), "아직 없음", font=f2, fill=(120, 120, 120))
            missing.append(top.split()[0])
        d.text((x, y + H + 6), top, font=f1, fill=(176, 24, 32))
        d.text((x, y + H + 6 + f1.size + 8), desc, font=f2, fill=(25, 25, 25))
    out = Path(args.out) if args.out else proj / "02_기획" / "콘티시트.jpg"
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, quality=90)
    print(f"저장했습니다: {out}  ({len(cells)}칸)")
    if missing:
        print("아직 없는 키프레임: " + ", ".join(missing))


if __name__ == "__main__":
    main()
