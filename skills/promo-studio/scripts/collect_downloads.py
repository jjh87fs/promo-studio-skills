"""웹(구독 계정)에서 만든 이미지, 영상, 음악을 다운로드 폴더에서 프로젝트 폴더로 옮긴다. 돈이 들지 않는다.

웹에서 생성하기 전에 표시를 해 두고(mark), 다운로드가 끝나면 그 뒤에 생긴 파일을 정해진 이름으로 가져온다(take).

예시:
  python collect_downloads.py mark --project <프로젝트>
  (웹에서 K3 이미지를 만들고 다운로드)
  python collect_downloads.py take --project <프로젝트> --to <프로젝트>/03_키프레임/K3.png --kind image
  -> 표시 뒤에 생긴 가장 새 이미지를 K3.png로 옮기고(형식이 다르면 png로 바꿈), 크기를 보여 준다.
     옮긴 뒤 표시를 새로 해 두므로, 다음 컷은 바로 take만 하면 된다.

  python collect_downloads.py list --project <프로젝트>     # 표시 뒤에 생긴 파일 목록만 보기

다운로드 폴더 기본값: ~/Downloads (다르면 --from)
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common as c  # noqa: E402

KINDS = {
    "image": {".png", ".jpg", ".jpeg", ".webp", ".heic"},
    "video": {".mp4", ".mov", ".webm"},
    "audio": {".mp3", ".wav", ".m4a", ".flac", ".aac"},
}
PARTIAL = {".crdownload", ".download", ".part", ".tmp"}
MARK = ".web_mark.json"


def mark_file(project):
    return Path(project) / MARK


def write_mark(project, src_dir):
    mark_file(project).write_text(json.dumps({"time": time.time(), "from": str(src_dir)}), encoding="utf-8")


def read_mark(project):
    f = mark_file(project)
    if not f.is_file():
        c.die("표시가 없습니다. 웹에서 만들기 전에 먼저 mark를 실행하세요.")
    return json.loads(f.read_text(encoding="utf-8"))


def candidates(src_dir, since, kind):
    exts = KINDS[kind] if kind else set().union(*KINDS.values())
    out = []
    for p in Path(src_dir).iterdir():
        if not p.is_file() or p.name.startswith("."):
            continue
        if p.suffix.lower() in PARTIAL or p.suffix.lower() not in exts:
            continue
        st = p.stat()
        if max(st.st_mtime, getattr(st, "st_birthtime", 0)) > since:
            out.append(p)
    return sorted(out, key=lambda p: p.stat().st_mtime)


def busy(src_dir):
    return any(p.suffix.lower() in PARTIAL for p in Path(src_dir).iterdir() if p.is_file())


def describe(path):
    ext = path.suffix.lower()
    if ext in KINDS["image"]:
        try:
            from PIL import Image
            with Image.open(path) as im:
                return f"{im.width}x{im.height}"
        except Exception:
            return ""
    if shutil.which("ffprobe"):
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height:format=duration",
                            "-of", "json", str(path)], capture_output=True, text=True)
        try:
            d = json.loads(r.stdout)
            v = next((s for s in d.get("streams", []) if s.get("width")), None)
            dur = float(d.get("format", {}).get("duration", 0))
            return (f"{v['width']}x{v['height']}, " if v else "") + f"{dur:.2f}초"
        except Exception:
            return ""
    return ""


def main():
    c.setup_console()
    ap = argparse.ArgumentParser(description="웹 생성 결과를 다운로드 폴더에서 가져오기")
    ap.add_argument("action", choices=["mark", "take", "list"])
    ap.add_argument("--project", required=True)
    ap.add_argument("--from", dest="src", default=str(Path.home() / "Downloads"), help="다운로드 폴더")
    ap.add_argument("--to", help="take: 저장할 경로 (예: 03_키프레임/K3.png)")
    ap.add_argument("--kind", choices=list(KINDS), help="image / video / audio")
    ap.add_argument("--wait", type=int, default=120, help="take: 파일이 나타날 때까지 기다릴 초 (기본 120)")
    ap.add_argument("--copy", action="store_true", help="옮기지 않고 복사 (다운로드 폴더에 원본을 남김)")
    args = ap.parse_args()

    project = Path(args.project).resolve()
    if not project.is_dir():
        c.die(f"프로젝트 폴더가 없습니다: {project}")
    src = Path(args.src).expanduser()
    if not src.is_dir():
        c.die(f"다운로드 폴더가 없습니다: {src}. 브라우저의 다운로드 위치를 --from 으로 알려 주세요.")

    if args.action == "mark":
        write_mark(project, src)
        print(f"표시했습니다. 이제 웹에서 만들고 다운로드하세요. (다운로드 폴더: {src})")
        return

    since = float(read_mark(project)["time"])
    if args.action == "list":
        files = candidates(src, since, args.kind)
        print(f"표시 뒤에 생긴 파일 {len(files)}개:" if files else "표시 뒤에 생긴 파일이 없습니다.")
        for p in files:
            print(f"  {p.name}  {describe(p)}")
        return

    if not args.to:
        c.die("take에는 --to 저장 경로가 필요합니다.")
    target = Path(args.to)
    deadline = time.time() + args.wait
    files = []
    while True:
        files = candidates(src, since, args.kind)
        if files and not busy(src):
            last = files[-1]
            size = last.stat().st_size
            time.sleep(1.5)
            if last.exists() and last.stat().st_size == size and size > 0:
                break
        if time.time() > deadline:
            c.die(f"{args.wait}초 동안 새 파일이 없습니다. 다운로드가 끝났는지, 다운로드 폴더가 {src}가 맞는지 확인하세요.")
        time.sleep(2)

    if len(files) > 1:
        print(f"표시 뒤에 파일이 {len(files)}개 있습니다. 가장 새 파일을 씁니다: " + ", ".join(p.name for p in files))
    got = files[-1]
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        backup = target.with_name(f"{target.stem}_old_{time.strftime('%H%M%S')}{target.suffix}")
        target.rename(backup)
        print(f"같은 이름이 있어 옛 파일을 {backup.name}로 바꿔 두었습니다.")

    if got.suffix.lower() in KINDS["image"] and target.suffix.lower() != got.suffix.lower():
        try:
            from PIL import Image
            with Image.open(got) as im:
                im.convert("RGBA" if target.suffix.lower() == ".png" else "RGB").save(target)
            if not args.copy:
                got.unlink()
        except Exception as e:
            c.die(f"이미지 형식을 바꾸지 못했습니다({e}). pip install pillow 뒤 다시 하거나 --to 확장자를 {got.suffix}로 하세요.")
    elif args.copy:
        shutil.copy2(got, target)
    else:
        shutil.move(str(got), target)

    write_mark(project, src)
    print(f"가져왔습니다: {got.name} -> {target}  {describe(target)}")


if __name__ == "__main__":
    main()
