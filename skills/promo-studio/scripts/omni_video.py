"""Gemini Omni 1.2 Flash(Gemini API)로 영상 클립을 만든다. GEMINI_API_KEY 하나로 쓴다.

--yes 없이 실행하면 예상 비용만 보여 주고 끝난다(돈이 들지 않는다).

예시 (첫 프레임과 끝 프레임으로 5초, 세로):
  python omni_video.py --first projects/<영상>/04_keyframes/s01.png --last projects/<영상>/04_keyframes/s01_end.png \
      --prompt-file projects/<영상>/05_clips/s01_omni.txt --duration 5 --aspect 9:16 --resolution 720p \
      --out projects/<영상>/05_clips/s01.mp4
  (비용 확인 뒤) 같은 명령 끝에 --yes

예시 (앞 결과를 말로 고치기):
  python omni_video.py --previous-id <interaction id> --prompt "Make the camera move slower. Keep everything else the same." \
      --duration 5 --out projects/<영상>/05_clips/s01_v2.mp4 --yes
"""
import argparse
import base64
import os
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common as c  # noqa: E402
from nb3_image import shrink_if_needed  # noqa: E402

MODEL = "gemini-omni-1.2-flash"
BASE = "https://generativelanguage.googleapis.com/v1beta"
# 2026-12-09 공식 가격(유료 등급, 출력 1초당 달러). 소리 포함. 입력 토큰 비용은 소액 별도.
PRICE = {"360p": 0.023, "720p": 0.07, "1080p": 0.104, "4k": 0.209}
ASPECTS = ["9:16", "16:9"]
MAX_REFS = 6  # 인물은 1명당 3장, 2명까지


def find_video(resp):
    """응답의 steps[] 안 model_output 에서 영상(data 또는 uri)을 찾는다."""
    found = None

    def walk(node):
        nonlocal found
        if isinstance(node, dict):
            if node.get("type") == "video" and (node.get("data") or node.get("uri")):
                found = node
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    walk(resp.get("steps", resp))
    if not found and isinstance(resp.get("output_video"), dict):
        found = resp["output_video"]
    return found


def fetch_uri(uri, key, out):
    """files URI는 처리 완료(ACTIVE)를 기다린 뒤 키를 붙여 내려받는다."""
    parsed = urllib.parse.urlparse(uri)
    path = parsed.path
    if "/files/" in path:
        file_name = path.split("/files/")[1].split(":")[0]
        meta_url = f"{BASE}/files/{file_name}"
        for _ in range(60):
            meta = c.http_json("GET", meta_url, headers={"x-goog-api-key": key}, timeout=60)
            state = meta.get("state", "ACTIVE")
            if state == "ACTIVE":
                break
            if state == "FAILED":
                c.die("영상 파일 처리에 실패했습니다: " + str(meta)[:500])
            time.sleep(5)
    req = urllib.request.Request(uri, headers={"x-goog-api-key": key})
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        with urllib.request.urlopen(req, timeout=600) as resp, open(out, "wb") as f:
            while True:
                chunk = resp.read(1 << 20)
                if not chunk:
                    break
                f.write(chunk)
    except Exception as e:  # noqa: BLE001
        c.die(f"영상을 내려받지 못했습니다: {e}")


def main():
    c.setup_console()
    ap = argparse.ArgumentParser(description="Gemini Omni 1.2 Flash 영상 생성")
    ap.add_argument("--prompt")
    ap.add_argument("--prompt-file")
    ap.add_argument("--first", help="첫 프레임 이미지")
    ap.add_argument("--last", help="끝 프레임 이미지 (첫 프레임과 함께, 길이 10초 이하)")
    ap.add_argument("--ref", action="append", default=[], help="참고 이미지 (최대 6장, 첫/끝 프레임과 함께 쓰지 않음)")
    ap.add_argument("--duration", type=int, help="초 (3～15, 끝 프레임이 있으면 3～10)")
    ap.add_argument("--resolution", default="720p", choices=list(PRICE))
    ap.add_argument("--aspect", default="9:16", choices=ASPECTS)
    ap.add_argument("--previous-id", help="앞 결과의 interaction id: 그 영상을 고치거나 이어 만든다")
    ap.add_argument("--task", choices=["image_to_video", "reference_to_video", "edit", "extend"],
                    help="모델이 이미지를 첫 화면으로 쓰지 않을 때만 쓰는 예비 설정 (공식: 먼저 말로 시도)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--yes", action="store_true", help="비용을 확인했고 실제로 생성한다")
    args = ap.parse_args()

    prompt = c.read_prompt(args)
    if not prompt:
        c.die("--prompt 또는 --prompt-file 로 프롬프트를 주세요. (영어 권장)")
    first = c.check_images([args.first] if args.first else [], label="첫 프레임")
    last = c.check_images([args.last] if args.last else [], label="끝 프레임")
    refs = c.check_images(args.ref, MAX_REFS, "참고 이미지")
    if last and not first:
        c.die("끝 프레임(--last)은 첫 프레임(--first)과 함께 넣어야 합니다.")
    if refs and (first or last):
        c.die("참고 이미지(--ref)와 첫/끝 프레임은 함께 쓰지 않습니다. 하나만 고르세요.")
    if not args.duration:
        args.duration = 10  # 모델 기본값
    hi = 10 if last else 15
    if not 3 <= args.duration <= hi:
        c.die(f"길이는 3～{hi}초입니다." + (" (끝 프레임을 넣으면 10초까지)" if last else ""))

    out = Path(args.out)
    cost = PRICE[args.resolution] * args.duration
    print(f"모델: {MODEL}")
    print(f"길이 {args.duration}초, 해상도 {args.resolution}, 비율 {args.aspect}")
    print(f"이미지: 첫 {len(first)}, 끝 {len(last)}, 참고 {len(refs)}" + (f", 이어 고치기 {args.previous_id}" if args.previous_id else ""))
    print(f"예상 비용: 약 {cost:.2f}달러 ({PRICE[args.resolution]}달러 x {args.duration}초, 소리 포함)")
    if not args.yes:
        print("\n아직 만들지 않았습니다. 사용자가 비용을 승인하면 같은 명령에 --yes 를 붙여 실행하세요.")
        return

    c.load_env()
    key = c.require_key("GEMINI_API_KEY")
    c.enforce_budget(out, cost)

    parts = [{"type": "image", "mime_type": m, "data": d} for m, d in shrink_if_needed(first + last + refs)]
    parts.append({"type": "text", "text": prompt})
    body = {
        "model": MODEL,
        "input": parts,
        "response_format": {
            "type": "video",
            "aspect_ratio": args.aspect,
            "resolution": args.resolution,
            "duration": f"{args.duration}s",
            "delivery": "uri",  # 4MB 넘는 영상은 uri 방식 권장(공식 안내)
        },
    }
    if args.previous_id:
        body["previous_interaction_id"] = args.previous_id
    if args.task:
        body["generation_config"] = {"video_config": {"task": args.task}}

    print("생성 중입니다. 길이와 해상도에 따라 몇 분 걸립니다. 창을 닫지 마세요...")
    started = time.time()
    resp = c.http_json(
        "POST",
        f"{BASE}/interactions",
        headers={"x-goog-api-key": key},
        body=body,
        timeout=1800,
    )
    c.record_spend(out, "omni_video", MODEL, cost, f"{args.duration}s {args.resolution}")

    if resp.get("status") in ("failed", "cancelled") or resp.get("errors"):
        c.die("생성에 실패했습니다: " + str(resp.get("errors") or resp)[:1500])
    video = find_video(resp)
    if not video:
        c.die("영상이 오지 않았습니다. 안전 필터에 걸렸을 수 있습니다. 응답: " + str(resp)[:1500])
    out.parent.mkdir(parents=True, exist_ok=True)
    if video.get("data"):
        out.write_bytes(base64.b64decode(video["data"]))
    else:
        fetch_uri(video["uri"], key, out)

    interaction_id = resp.get("id", "")
    c.save_json(
        out.with_suffix(".json"),
        {
            "model": MODEL,
            "created": datetime.now().isoformat(timespec="seconds"),
            "seconds_taken": round(time.time() - started),
            "prompt": prompt,
            "first": [str(p) for p in first],
            "last": [str(p) for p in last],
            "refs": [str(p) for p in refs],
            "duration": args.duration,
            "resolution": args.resolution,
            "aspect": args.aspect,
            "previous_id": args.previous_id,
            "task": args.task,
            "interaction_id": interaction_id,
            "estimated_cost_usd": round(cost, 3),
        },
    )
    print(f"저장했습니다: {out}")
    if interaction_id:
        print(f"이 영상을 말로 고치거나 이어 만들려면: --previous-id {interaction_id}")


if __name__ == "__main__":
    main()
