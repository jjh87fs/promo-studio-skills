"""편집 전에 클립을 정리한다: 쓸 구간만 프레임 수에 맞춰 자르고, 프레임 속도와 크기를 맞추고,
같은 필름 입자와 색 보정(LUT)을 입힌다. 돈이 들지 않는다. FFmpeg가 필요하다.

편집 목록 <프로젝트>/06_편집/edit.json:
{
  "fps": 24, "width": 1920, "height": 1080,
  "grain": 5,                      # 필름 입자 세기 (0이면 없음, 3～8 권장)
  "lut": null,                     # 모든 컷에 입힐 .cube 파일 (06_편집 기준 경로)
  "cuts": [
    {"name": "s1", "clip": "S1_a", "in": 0.2, "frames": 52},
    {"name": "s4", "clip": "S4_c", "in": 0.5, "frames": 72, "speed": 1.0},
    {"name": "s9", "clip": "S9_a", "in": 0.1, "frames": 84, "lut": "warm_fix.cube"}
  ]
}
- clip: 04_영상클립 안의 파일 이름(확장자 없이)
- in: 클립에서 쓰기 시작할 초 / frames: 쓸 길이(프레임 수). 길이(초) = frames / fps
- speed: 1.4면 1.4배 빠르게 (기본 1)

예시:
  python conform.py --project <프로젝트>
  -> <프로젝트>/06_편집/hf/assets/<name>.mp4 와, HyperFrames에 붙일 <video> 줄을 출력
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common as c  # noqa: E402


def main():
    c.setup_console()
    ap = argparse.ArgumentParser(description="편집 전 클립 정리")
    ap.add_argument("--project", required=True)
    ap.add_argument("--edit", help="편집 목록 (기본: <프로젝트>/06_편집/edit.json)")
    ap.add_argument("--out-dir", help="저장 폴더 (기본: <프로젝트>/06_편집/hf/assets)")
    ap.add_argument("--only", action="append", default=[], help="이 이름의 컷만 다시 만든다 (여러 번 가능)")
    args = ap.parse_args()
    if not shutil.which("ffmpeg"):
        c.die("FFmpeg가 없습니다. macOS: brew install ffmpeg / Windows: winget install Gyan.FFmpeg")

    proj = Path(args.project).resolve()
    edit_dir = proj / "06_편집"
    edit_file = Path(args.edit) if args.edit else edit_dir / "edit.json"
    if not edit_file.is_file():
        c.die(f"편집 목록이 없습니다: {edit_file}")
    E = json.loads(edit_file.read_text(encoding="utf-8"))
    fps = int(E.get("fps", 24))
    W, H = int(E.get("width", 1920)), int(E.get("height", 1080))
    grain = float(E.get("grain", 0))
    out_dir = Path(args.out_dir) if args.out_dir else edit_dir / "hf" / "assets"
    out_dir.mkdir(parents=True, exist_ok=True)
    clips = proj / "04_영상클립"

    t = 0.0
    lines = []
    for cut in E["cuts"]:
        name, frames = cut["name"], int(cut["frames"])
        dur = frames / fps
        if args.only and name not in args.only:
            lines.append((name, t, dur))
            t += dur
            continue
        src = None
        for ext in (".mp4", ".mov", ".webm"):
            p = clips / f"{cut['clip']}{ext}"
            if p.is_file():
                src = p
                break
        if not src:
            c.die(f"클립이 없습니다: {clips / cut['clip']}.mp4")
        speed = float(cut.get("speed", 1.0))
        vf = [f"setpts=(PTS-STARTPTS)/{speed}", f"fps={fps}",
              f"scale={W}:{H}:force_original_aspect_ratio=increase", f"crop={W}:{H}"]
        lut = cut.get("lut", E.get("lut"))
        if lut:
            lp = (edit_dir / lut).resolve()
            if not lp.is_file():
                c.die(f"LUT 파일이 없습니다: {lp}")
            vf.append(f"lut3d='{lp.as_posix()}'")
        g = float(cut.get("grain", grain))
        if g > 0:
            vf.append(f"noise=c0s={g:g}:c0f=t+u")
        vf.append("format=yuv420p")
        out = out_dir / f"{name}.mp4"
        cmd = ["ffmpeg", "-v", "error", "-y", "-ss", str(cut.get("in", 0)), "-i", str(src),
               "-vf", ",".join(vf), "-frames:v", str(frames), "-an",
               "-c:v", "libx264", "-crf", "14", "-preset", "slow", "-g", str(fps // 2), "-r", str(fps),
               "-movflags", "+faststart", str(out)]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            c.die(f"{name} 정리 실패:\n{r.stderr[-1200:]}")
        print(f"{name}: {src.name} {cut.get('in', 0)}초부터 {frames}프레임({dur:.3f}초) -> {out.name}")
        lines.append((name, t, dur))
        t += dur

    print(f"\n전체 길이: {t:.3f}초 ({round(t * fps)}프레임)")
    print("HyperFrames index.html에 붙일 줄:")
    for name, start, dur in lines:
        print(f'  <video id="v_{name}" class="clip" src="assets/{name}.mp4" data-start="{start:.4f}" '
              f'data-duration="{dur:.4f}" data-track-index="0" muted playsinline></video>')


if __name__ == "__main__":
    main()
