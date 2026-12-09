"""Gemini에게 영상을 보고 듣게 해서 검수 의견을 받는다. 에이전트는 소리를 들을 수 없으므로
소리 검수(음악 시안 비교, 효과음 크기, 끊김)와 전체 흐름 점검에 쓴다. GEMINI_API_KEY가 필요하다.

--yes 없이 실행하면 예상 비용만 보여 준다.
Gemini의 지적은 참고 의견이다. 화면 지적은 프레임을 직접 뽑아 확인한 뒤에만 고친다.

예시:
  python gemini_review.py <프로젝트>/07_완성/draft.mp4 --prompt-file <프로젝트>/06_편집/review_prompt.txt --yes
  python gemini_review.py <프로젝트>/05_음악/곡A_1.mp3 <프로젝트>/05_음악/곡A_2.mp3 --prompt "..." --yes
결과: 화면 출력 + <프로젝트>/06_편집/reviews/<파일이름>_review.md
"""
import argparse
import base64
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common as c  # noqa: E402

MODEL_DEFAULT = "gemini-3.1-pro-preview"
BASE = "https://generativelanguage.googleapis.com/v1beta/models/"
COST_GUESS = {"video": 0.08, "audio": 0.03}  # 한 번 검수 추정(30초 영상 6fps, 3분 곡)

DEFAULT_VIDEO_PROMPT = """You are a strict commercial post-production QC reviewer. Watch AND listen to the whole video.
1. Visual defects with timestamps: morphing, extra or missing limbs, objects appearing or vanishing, product design changes, frozen motion, jump cuts, flicker, unwanted text.
2. Audio defects with timestamps: clipping, abrupt cuts, music too loud over effects or narration, sound out of sync, unwanted speech.
   If there is narration: is every word clear, are names and numbers pronounced correctly, does the voice match the on-screen captions?
3. Does the story read clearly from start to end? Say what a first-time viewer understands.
4. Score 0-10: story, product clarity, motion quality, audio, overall.
Answer in Korean. Be concise and concrete."""

DEFAULT_AUDIO_PROMPT = """Listen to this music track for use under a short commercial.
Describe: genre, tempo feel, instruments, mood, where it builds and drops (timestamps), any vocals or words, any harsh or awkward parts.
Then say which 30-second window would fit a commercial best, with start time. Answer in Korean, concise."""


def main():
    c.setup_console()
    ap = argparse.ArgumentParser(description="Gemini 시청, 청취 검수")
    ap.add_argument("files", nargs="+")
    ap.add_argument("--prompt")
    ap.add_argument("--prompt-file")
    ap.add_argument("--model", default=MODEL_DEFAULT)
    ap.add_argument("--fps", type=float, default=6, help="영상에서 1초에 볼 프레임 수")
    ap.add_argument("--yes", action="store_true")
    args = ap.parse_args()

    files = [Path(f) for f in args.files]
    for f in files:
        if not f.is_file():
            c.die(f"파일이 없습니다: {f}")
    kinds = ["video" if f.suffix.lower() in (".mp4", ".mov", ".webm") else "audio" for f in files]
    cost = sum(COST_GUESS[k] for k in kinds)
    print(f"예상 비용: 약 {cost:.2f}달러 ({len(files)}개 파일, 모델 {args.model})")
    if not args.yes:
        print("실제로 검수하려면 같은 명령 끝에 --yes를 붙이세요.")
        return
    c.load_env()
    key = c.require_key("GEMINI_API_KEY")
    c.enforce_budget(files[0], cost)
    user_prompt = c.read_prompt(args)

    for f, kind in zip(files, kinds):
        data_path = f
        tmp = None
        if kind == "video":
            if not shutil.which("ffmpeg"):
                c.die("영상 검수에는 FFmpeg가 필요합니다.")
            tmp = Path(tempfile.mkdtemp()) / "review.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(f), "-vf", "scale=960:-2", "-crf", "28",
                            "-c:a", "aac", "-b:a", "128k", str(tmp)], check=True)
            data_path = tmp
        size_mb = data_path.stat().st_size / 1e6
        if size_mb > 19:
            c.die(f"{f.name}이 너무 큽니다({size_mb:.0f}MB). 60초 이하로 잘라 주세요.")
        mime = "video/mp4" if kind == "video" else ("audio/wav" if f.suffix.lower() == ".wav" else "audio/mp3")
        part = {"inlineData": {"mimeType": mime, "data": base64.b64encode(data_path.read_bytes()).decode()}}
        if kind == "video":
            part["videoMetadata"] = {"fps": args.fps}
        prompt = user_prompt or (DEFAULT_VIDEO_PROMPT if kind == "video" else DEFAULT_AUDIO_PROMPT)
        body = {"contents": [{"parts": [part, {"text": prompt}]}]}
        print(f"\n검수 중: {f.name} (1～3분 걸립니다)")
        d = c.http_json("POST", BASE + args.model + ":generateContent", headers={"x-goog-api-key": key}, body=body, timeout=600)
        try:
            text = d["candidates"][0]["content"]["parts"][-1]["text"]
        except (KeyError, IndexError):
            c.die("응답에서 검수 내용을 찾지 못했습니다:\n" + str(d)[:1500])
        print(f"===== {f.name}\n{text}")
        proj = c.project_dir_of(f)
        if proj:
            out = proj / "06_편집" / "reviews" / f"{f.stem}_review.md"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(f"# {f.name} 검수 ({datetime.now():%Y-%m-%d %H:%M}, {args.model})\n\n{text}\n", encoding="utf-8")
            print(f"저장: {out}")
        c.record_spend(f, "gemini_review", args.model, COST_GUESS[kind], f.name)
        if tmp:
            shutil.rmtree(tmp.parent, ignore_errors=True)


if __name__ == "__main__":
    main()
