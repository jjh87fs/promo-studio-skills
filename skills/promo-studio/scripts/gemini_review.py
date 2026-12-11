"""Gemini에게 영상을 보고 듣게 해서 검수 의견을 받는다. GEMINI_API_KEY가 필요하다.

**사용자가 이 대화에서 "Gemini로 검수해 줘"처럼 직접 요청했을 때만 쓴다.** 기획, 검수, 고르기 같은
판단은 지금 대화하는 모델이 한다(promo-studio의 "판단은 외부 AI에 넘기지 않는다"). 에이전트가 스스로
판단하기 어렵다고 이 스크립트를 부르지 않는다. 소리는 audio_check.py로 숫자와 그림을 만들어 직접 보고,
들어야만 아는 것은 사용자에게 묻는다. 그래서 실행에는 --user-requested가 꼭 필요하다.

--yes 없이 실행하면 예상 비용만 보여 준다.
Gemini의 지적은 참고 의견이다. 화면 지적은 프레임을 직접 뽑아 확인한 뒤에만 고친다.

예시:
  python gemini_review.py <프로젝트>/07_완성/draft.mp4 --prompt-file <프로젝트>/06_편집/review_prompt.txt --user-requested --yes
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
    ap.add_argument("--user-requested", action="store_true",
                    help="사용자가 이 대화에서 Gemini 검수를 직접 요청했다 (이것 없이는 실행하지 않는다)")
    args = ap.parse_args()
    if not args.user_requested:
        c.die("Gemini 검수는 사용자가 직접 요청했을 때만 씁니다. 판단은 지금 대화하는 모델이 하세요.\n"
              "소리는 audio_check.py, 화면은 clip_sheet.py로 직접 확인합니다. "
              "사용자가 요청했다면 --user-requested를 붙이세요.")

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
