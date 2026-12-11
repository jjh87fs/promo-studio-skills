"""소리를 숫자와 그림으로 바꿔, 지금 대화하는 모델이 직접 소리를 판단하게 한다. 돈이 들지 않는다. FFmpeg가 필요하다.
외부 AI에게 "들어 보고 평가해 줘"를 맡기지 않기 위한 도구다.

재는 것 (파일마다):
- 길이, 소리 크기(Integrated LUFS), 최대 피크(True peak), 소리 폭(LRA)
- 피크가 -1 dBTP를 넘는 곳(찌그러짐 위험), 0.5초 넘는 무음 구간
- 그림: 파형(<이름>_wave.png), 주파수 그림(<이름>_spec.png). 모델이 그림을 열어 크게 바뀌는 지점, 갑자기 끊기는 곳, 말과 음악이 겹치는 곳을 본다

예시:
  python audio_check.py <프로젝트>/07_완성/draft.mp4
  python audio_check.py <프로젝트>/05_음악/곡A_1.mp3 <프로젝트>/05_음악/곡A_2.mp3
  -> 화면에 숫자, 그림은 <파일 폴더>/audio_check/
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common as c  # noqa: E402


def ff(args):
    return subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *args], capture_output=True, text=True)


def has_audio(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
                        "-of", "csv=p=0", str(path)], capture_output=True, text=True)
    return bool(r.stdout.strip())


def duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def loudness(path):
    err = ff(["-i", str(path), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr
    tail = err[err.rfind("Summary:"):] if "Summary:" in err else err

    def grab(label):
        m = re.search(label + r":\s*(-?[\d.]+|-inf)", tail)
        return m.group(1) if m else "?"
    return grab("I"), grab("LRA"), grab("Peak")


def hot_spots(path, limit=-1.0):
    """0.1초 단위 최대 피크가 limit dBFS를 넘는 시간."""
    err = ff(["-i", str(path), "-vn", "-af",
              "asetnsamples=4800,astats=metadata=1:reset=1,ametadata=print:key=lavfi.astats.Overall.Peak_level",
              "-f", "null", "-"]).stderr
    times, t = [], None
    for line in err.splitlines():
        m = re.search(r"pts_time:([\d.]+)", line)
        if m:
            t = float(m.group(1))
        m = re.search(r"Peak_level=(-?[\d.]+|-inf)", line)
        if m and t is not None and m.group(1) != "-inf" and float(m.group(1)) > limit:
            times.append(t)
    spans = []
    for x in times:
        if spans and x - spans[-1][1] <= 0.15:
            spans[-1][1] = x
        else:
            spans.append([x, x])
    return spans


def silences(path, noise="-45dB", d=0.5):
    err = ff(["-i", str(path), "-vn", "-af", f"silencedetect=noise={noise}:d={d}", "-f", "null", "-"]).stderr
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", err)]
    ends = [float(x) for x in re.findall(r"silence_end: (-?[\d.]+)", err)]
    return list(zip(starts, ends + [None] * (len(starts) - len(ends))))


def pictures(path, out_dir, dur):
    out_dir.mkdir(parents=True, exist_ok=True)
    w = max(1200, min(4000, int(dur * 80)))
    wave = out_dir / f"{path.stem}_wave.png"
    spec = out_dir / f"{path.stem}_spec.png"
    ff(["-y", "-i", str(path), "-filter_complex",
        f"[0:a]aformat=channel_layouts=mono,showwavespic=s={w}x240:colors=0x2563eb:scale=sqrt", "-frames:v", "1", str(wave)])
    ff(["-y", "-i", str(path), "-lavfi", f"showspectrumpic=s={w}x360:legend=1:scale=log", "-frames:v", "1", str(spec)])
    return [p for p in (wave, spec) if p.is_file()]


def main():
    c.setup_console()
    ap = argparse.ArgumentParser(description="소리를 숫자와 그림으로 재기")
    ap.add_argument("files", nargs="+")
    ap.add_argument("--target", type=float, default=-14.0, help="목표 소리 크기 LUFS (SNS 기본 -14)")
    ap.add_argument("--no-pictures", action="store_true")
    args = ap.parse_args()
    if not shutil.which("ffmpeg"):
        c.die("FFmpeg가 없습니다. macOS: brew install ffmpeg / Windows: winget install Gyan.FFmpeg")

    for f in map(Path, args.files):
        print(f"\n== {f.name}")
        if not f.is_file():
            print("  파일이 없습니다.")
            continue
        if not has_audio(f):
            print("  소리가 없습니다.")
            continue
        dur = duration(f)
        i, lra, peak = loudness(f)
        print(f"  길이 {dur:.2f}초, 소리 크기 {i} LUFS (목표 {args.target:g}), 최대 피크 {peak} dBFS, 소리 폭 {lra} LU")
        try:
            gap = float(i) - args.target
            if abs(gap) > 1.5:
                print(f"  -> 목표보다 {abs(gap):.1f} LU {'큼' if gap > 0 else '작음'}")
        except ValueError:
            pass
        spans = hot_spots(f)
        if spans:
            print("  피크 -1 dBFS 넘는 곳 (찌그러짐 위험): " + ", ".join(f"{a:.1f}～{b + 0.1:.1f}초" for a, b in spans[:12]))
        sil = silences(f)
        if sil:
            print("  무음(0.5초 넘게): " + ", ".join(f"{a:.2f}～{(b if b is not None else dur):.2f}초" for a, b in sil[:12]))
        if not args.no_pictures:
            pics = pictures(f, f.parent / "audio_check", dur)
            for p in pics:
                print(f"  그림: {p}")
    print("\n그림을 열어 직접 본다(Claude Code는 Read, Codex는 view_image). 좋고 나쁨의 최종 판단은 사용자가 듣고 한다.")


if __name__ == "__main__":
    main()
