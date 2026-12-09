"""음악의 빠르기(BPM), 박자 위치, 0.5초 단위 소리 크기를 잰다. 돈이 들지 않는다.
컷 경계를 박자에 맞추고, 음악이 커지는 지점(드롭)을 찾는 데 쓴다.

librosa가 있으면 박자를 찾는다 (pip install librosa). 없으면 --bpm과 --offset으로 박자표만 만든다.
Suno 플러그인을 쓰면 audio-analysis 도구가 같은 정보를 준다. 그때는 이 스크립트가 필요 없다.

예시:
  python beats.py <프로젝트>/05_음악/곡A_1.mp3
  python beats.py <프로젝트>/05_음악/곡A_1.mp3 --bpm 120 --offset 0.18 --length 30
결과: 같은 폴더의 <파일이름>_beats.json, 화면에는 요약
"""
import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common as c  # noqa: E402


def main():
    c.setup_console()
    ap = argparse.ArgumentParser(description="음악 박자 분석")
    ap.add_argument("audio", nargs="+")
    ap.add_argument("--bpm", type=float, help="빠르기를 알고 있으면 직접 넣는다")
    ap.add_argument("--offset", type=float, default=0.0, help="첫 박자 시간(초)")
    ap.add_argument("--length", type=float, default=30.0, help="박자표를 만들 길이(초)")
    args = ap.parse_args()

    for f in args.audio:
        f = Path(f)
        info = {"file": f.name}
        try:
            import librosa
            import numpy as np
            import warnings

            warnings.filterwarnings("ignore")
            y, sr = librosa.load(str(f), sr=22050)
            tempo, beats = librosa.beat.beat_track(y=y, sr=sr)
            bt = librosa.frames_to_time(beats, sr=sr)
            rms = librosa.feature.rms(y=y, hop_length=sr // 2)[0]
            info.update({
                "duration": round(len(y) / sr, 2),
                "bpm": round(float(np.atleast_1d(tempo)[0]), 1),
                "beats": [round(float(x), 3) for x in bt],
                "loudness_db_per_0.5s": [round(float(20 * np.log10(x + 1e-5)), 1) for x in rms],
            })
            if args.bpm:
                info["bpm_given"] = args.bpm
        except ImportError:
            if not args.bpm:
                c.die("librosa가 없습니다. 'pip install librosa'로 설치하거나 --bpm과 --offset을 넣어 주세요.")
            step = 60.0 / args.bpm
            n = int((args.length - args.offset) / step) + 1
            info.update({"bpm": args.bpm, "beats": [round(args.offset + i * step, 3) for i in range(n)],
                         "note": "librosa 없이 BPM과 첫 박자로 만든 박자표"})
        out = f.with_name(f.stem + "_beats.json")
        out.write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
        b = info["beats"]
        print(f"== {f.name}: {info.get('duration', '?')}초, BPM {info['bpm']}, 첫 박자 {b[0] if b else '?'}초")
        bar = 4 * 60.0 / info["bpm"] if info["bpm"] else 0
        if bar:
            print(f"   한 마디(4박) = {bar:.3f}초, 두 박 = {bar / 2:.3f}초")
        if "loudness_db_per_0.5s" in info:
            print("   0.5초마다 소리 크기(dB): " + " ".join(f"{x:.0f}" for x in info["loudness_db_per_0.5s"][:80]))
        print(f"   저장: {out}")


if __name__ == "__main__":
    main()
