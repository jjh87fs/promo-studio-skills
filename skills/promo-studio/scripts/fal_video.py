"""fal.ai 영상 모델로 키프레임을 영상 클립으로 만든다.

--yes 없이 실행하면 예상 비용만 보여 주고 끝난다(업로드도, 과금도 없다).

예시 (Kling 4, 첫 프레임과 끝 프레임, 5초, 720p):
  python fal_video.py --model kling4 --first s01.png --last s01_end.png \
      --prompt-file s01_motion.txt --duration 5 --resolution 720p --out projects/<영상>/05_clips/s01.mp4

오래 걸려 중간에 끊겼으면:
  python fal_video.py --resume projects/<영상>/05_clips/s01.json
"""
import argparse
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common as c  # noqa: E402

QUEUE = "https://queue.fal.run/"

# 2026-12-09 fal.ai 모델 페이지(llms.txt)에서 확인한 값. 가격은 출력 1초당 달러.
MODELS = {
    "kling4": {
        "label": "Kling 4.0 이미지→영상",
        "endpoint": "kling/v4/image-to-video",
        "first": "start_image_url", "first_required": True,
        "last": "end_image_url",
        "middle": "middle_image_urls", "middle_max": 8,
        "duration": ("int", 3, 30),
        "res": {"720p": 0.157, "1080p": 0.235, "4k": 0.549}, "res_default": "720p",
        "aspect": None,          # 필드 없음: 키프레임 비율이 곧 영상 비율
        "audio": None,
        "shots": True,
    },
    "kling4-ref": {
        "label": "Kling 4.0 참고 이미지→영상 (참고 최대 10장, 비율 지정 가능)",
        "endpoint": "kling/v4/reference-to-video",
        "first": "start_image_url", "first_required": False,
        "last": "end_image_url",
        "middle": "middle_image_urls", "middle_max": 8,
        "refs": "image_urls", "refs_max": 10,
        "image_total_max": 10,   # 첫, 중간, 끝, 참고 이미지를 모두 합해 10장
        "duration": ("int", 3, 30),
        "res": {"720p": 0.157, "1080p": 0.235, "4k": 0.549}, "res_default": "720p",
        "aspect": ["auto", "16:9", "9:16", "1:1", "4:3", "3:4", "21:9"], "aspect_default": "9:16",
        "audio": None,
        "shots": True,
        "prompt_or_shots": True,
    },
    "seedance25flash": {
        "label": "Seedance 2.5 Flash 이미지→영상",
        "endpoint": "bytedance/seedance-2.5/flash/image-to-video",
        "first": "image_url", "first_required": True,
        "last": "end_image_url",
        "duration": ("str", 4, 30),
        "res": {"480p": 0.1345, "720p": 0.3024}, "res_default": "720p",
        "aspect": None,          # 이미지→영상은 항상 auto
        "audio": "generate_audio",
        "last_frame": True,
    },
    "seedance20mini": {
        "label": "Seedance 2.0 Mini 이미지→영상 (싼 시험용)",
        "endpoint": "bytedance/seedance-2.0/mini/image-to-video",
        "first": "image_url", "first_required": True,
        "last": "end_image_url",
        "duration": ("str", 4, 15),
        "res": {"480p": 0.0721, "720p": 0.1547}, "res_default": "480p",
        "aspect": ["auto", "21:9", "16:9", "4:3", "1:1", "3:4", "9:16"],
        "audio": "generate_audio",
        "last_frame": True,
    },
    "happywan": {
        "label": "HappyWan 이미지→영상 (최대 45초, 여러 장면 한 번에)",
        "endpoint": "alibaba/happy-wan/image-to-video",
        "first": "start_image_url", "first_required": False,
        "last": "end_image_url",
        "duration": ("int", 2, 45),
        "res": {"480p": 0.05, "720p": 0.10, "1080p": 0.20}, "res_default": "720p",
        "aspect": ["adaptive", "21:9", "16:9", "4:3", "1:1", "3:4", "9:16"],
        "audio": "audio",
        "prompt_required": True,
    },
    "happywan-ref": {
        "label": "HappyWan 참고 이미지→영상 (참고 최대 50장, 프롬프트에서 Image 1로 부름)",
        "endpoint": "alibaba/happy-wan/reference-to-video",
        "refs": "reference_image_urls", "refs_max": 50,
        "duration": ("int", 2, 45),
        "res": {"480p": 0.05, "720p": 0.10, "1080p": 0.20}, "res_default": "720p",
        "aspect": ["adaptive", "21:9", "16:9", "4:3", "1:1", "3:4", "9:16"],
        "audio": "audio",
        "prompt_required": True,
    },
}


def upload(path):
    """로컬 이미지를 fal이 읽을 수 있는 주소로 바꾼다."""
    try:
        import fal_client  # pip install fal-client
    except ImportError:
        fal_client = None
        reason = "fal-client가 없어"
    if fal_client is not None:
        try:
            return fal_client.upload_file(str(path))
        except Exception as e:  # noqa: BLE001  키 오류, 네트워크 오류 등
            msg = str(e)
            if "401" in msg or "403" in msg or "Unauthorized" in msg:
                c.die("fal.ai가 키를 거절했습니다(401/403). .env의 FAL_KEY를 다시 확인하세요.")
            reason = f"fal 업로드가 실패해({msg[:120]})"
    size = Path(path).stat().st_size
    print(
        f"  {reason} 이미지를 요청에 직접 담아 보냅니다 ({size / 1e6:.1f}MB). "
        "거절되면 'pip install fal-client'와 네트워크 승인을 확인하세요."
    )
    return f"data:{c.mime_of(path)};base64,{c.b64_file(path)}"


def auth(key):
    return {"Authorization": f"Key {key}"}


def wait_and_fetch(job, key, wait_minutes):
    status_url, response_url = job["status_url"], job["response_url"]
    deadline = time.time() + wait_minutes * 60
    last = None
    while True:
        st = c.http_json("GET", status_url, headers=auth(key), timeout=60)
        state = st.get("status")
        if state != last:
            pos = st.get("queue_position")
            print(f"  상태: {state}" + (f" (대기 순서 {pos})" if pos is not None else ""))
            last = state
        if state == "COMPLETED":
            break
        if time.time() > deadline:
            print(
                f"\n{wait_minutes}분이 지나도 끝나지 않았습니다. 서버에서는 계속 만들고 있습니다.\n"
                f"나중에 이어 받기: python {Path(__file__).name} --resume {job['_json']}"
            )
            sys.exit(3)
        time.sleep(10)
    return c.http_json("GET", response_url, headers=auth(key), timeout=120)


def file_url(value):
    if isinstance(value, dict):
        return value.get("url")
    if isinstance(value, str):
        return value
    return None


def finish(job, result):
    if result.get("error") or result.get("detail"):
        c.die("영상 생성이 실패했습니다: " + json.dumps(result, ensure_ascii=False)[:2000])
    url = file_url(result.get("video"))
    if not url:
        c.die("결과에 영상 주소가 없습니다: " + json.dumps(result, ensure_ascii=False)[:1000])
    out = Path(job["out"])
    c.download(url, out)
    print(f"저장했습니다: {out}")
    lf = file_url(result.get("last_frame"))
    if lf:
        lf_path = out.with_name(out.stem + "_lastframe.png")
        c.download(lf, lf_path)
        print(f"마지막 프레임 저장: {lf_path} (다음 장면의 첫 프레임으로 쓸 수 있음)")
    job["status"] = "done"
    job["finished"] = datetime.now().isoformat(timespec="seconds")
    job["seed"] = result.get("seed")
    c.save_json(job["_json"], job)


def main():
    c.setup_console()
    ap = argparse.ArgumentParser(description="fal.ai 영상 생성")
    ap.add_argument("--model", choices=list(MODELS))
    ap.add_argument("--prompt")
    ap.add_argument("--prompt-file")
    ap.add_argument("--first", help="첫 프레임 이미지")
    ap.add_argument("--last", help="끝 프레임 이미지")
    ap.add_argument("--middle", action="append", default=[], help="(kling4) 중간 키프레임. 순서대로 여러 번")
    ap.add_argument("--ref", action="append", default=[], help="(happywan-ref) 참고 이미지. 순서가 Image 1, 2...")
    ap.add_argument("--duration", type=int, help="길이(초)")
    ap.add_argument("--resolution")
    ap.add_argument("--aspect")
    ap.add_argument("--no-audio", action="store_true", help="소리 없이 만든다")
    ap.add_argument("--return-last-frame", action="store_true", help="(Seedance) 마지막 프레임 이미지도 받는다")
    ap.add_argument("--shots", help="(kling4, kling4-ref) 장면별 프롬프트 JSON 파일: [{\"prompt\": ..., \"duration\": 5}, ...]")
    ap.add_argument("--extra", help="모델 페이지의 추가 입력값(JSON). 예: '{\"multi_prompt\": [...]}'")
    ap.add_argument("--out", help="저장할 영상 경로 (.mp4)")
    ap.add_argument("--wait", type=int, default=25, help="결과를 기다릴 최대 시간(분)")
    ap.add_argument("--resume", help="중간에 끊긴 작업의 .json 파일")
    ap.add_argument("--yes", action="store_true", help="비용을 확인했고 실제로 생성한다")
    ap.add_argument("--list", action="store_true", help="쓸 수 있는 모델과 가격을 보여 준다")
    args = ap.parse_args()

    if args.list:
        for name, m in MODELS.items():
            prices = ", ".join(f"{r} {p}달러/초" for r, p in m["res"].items())
            lo, hi = m["duration"][1], m["duration"][2]
            print(f"{name}: {m['label']}\n  {lo}～{hi}초, {prices}")
        return

    if args.resume:
        c.load_env()
        key = c.require_key("FAL_KEY")
        job = json.loads(Path(args.resume).read_text(encoding="utf-8"))
        job["_json"] = args.resume
        print(f"이어 받는 중: {job.get('model')} / {job.get('request_id')}")
        finish(job, wait_and_fetch(job, key, args.wait))
        return

    if not args.model or not args.out:
        c.die("--model, --out 은 꼭 필요합니다. 모델 목록은 --list")
    m = MODELS[args.model]
    prompt = c.read_prompt(args)
    shots = None
    if args.shots:
        if not m.get("shots"):
            c.die(f"{args.model} 모델은 --shots 를 받지 않습니다. kling4 또는 kling4-ref 를 쓰세요.")
        shots = json.loads(Path(args.shots).read_text(encoding="utf-8-sig"))
        if not isinstance(shots, list) or not shots or not all(
            isinstance(x, dict) and x.get("prompt") and isinstance(x.get("duration"), int) for x in shots
        ):
            c.die('--shots 파일은 [{"prompt": "...", "duration": 5}, ...] 형식이어야 합니다.')
        total = sum(x["duration"] for x in shots)
        if args.duration and args.duration != total:
            c.die(f"--duration({args.duration})과 장면 길이 합({total})이 다릅니다. --duration 을 빼거나 맞춰 주세요.")
        args.duration = total
    if not args.duration:
        c.die("--duration(초)이 필요합니다.")
    if m.get("prompt_required") and not prompt:
        c.die(f"{args.model} 모델은 프롬프트가 꼭 필요합니다.")
    if m.get("prompt_or_shots") and not (prompt or shots):
        c.die(f"{args.model} 모델은 프롬프트나 --shots 중 하나가 꼭 필요합니다.")

    kind, lo, hi = m["duration"]
    if not lo <= args.duration <= hi:
        c.die(f"{args.model} 모델의 길이는 {lo}～{hi}초입니다.")
    res = args.resolution or m["res_default"]
    if res not in m["res"]:
        c.die(f"{args.model} 모델의 해상도는 {', '.join(m['res'])} 중 하나입니다.")

    first = c.check_images([args.first] if args.first else [], label="첫 프레임")
    last = c.check_images([args.last] if args.last else [], label="끝 프레임")
    middle = c.check_images(args.middle, m.get("middle_max"), "중간 키프레임")
    refs = c.check_images(args.ref, m.get("refs_max"), "참고 이미지")
    if m.get("first_required") and not first:
        c.die(f"{args.model} 모델은 --first(첫 프레임)가 꼭 필요합니다.")
    if first and not m.get("first"):
        c.die(f"{args.model} 모델은 첫 프레임을 받지 않습니다. --ref 를 쓰세요.")
    if refs and not m.get("refs"):
        c.die(f"{args.model} 모델은 참고 이미지를 받지 않습니다. kling4-ref 또는 happywan-ref 를 쓰세요.")
    if m.get("refs") and not refs and not m.get("first"):
        c.die("참고 이미지(--ref)를 1장 이상 넣어 주세요.")
    if middle and not m.get("middle"):
        c.die(f"{args.model} 모델은 중간 키프레임을 받지 않습니다. kling4 또는 kling4-ref 를 쓰세요.")
    n_images = len(first) + len(last) + len(middle) + len(refs)
    if m.get("image_total_max") and n_images > m["image_total_max"]:
        c.die(f"{args.model} 모델은 이미지를 모두 합해 {m['image_total_max']}장까지 받습니다. 지금 {n_images}장입니다.")
    if not args.aspect and m.get("aspect_default"):
        args.aspect = m["aspect_default"]
    if args.aspect and not m.get("aspect"):
        c.die(f"{args.model} 모델은 비율을 따로 받지 않습니다. 키프레임 비율을 따라갑니다.")
    if args.aspect and args.aspect not in m["aspect"]:
        c.die(f"비율은 {', '.join(m['aspect'])} 중 하나입니다.")

    cost = m["res"][res] * args.duration
    print(f"모델: {m['label']} ({m['endpoint']})")
    print(f"길이 {args.duration}초, 해상도 {res}" + (f", 비율 {args.aspect}" if args.aspect else ""))
    print(f"이미지: 첫 {len(first)}, 끝 {len(last)}, 중간 {len(middle)}, 참고 {len(refs)}")
    if shots:
        print(f"장면 {len(shots)}개: " + ", ".join(f"{x['duration']}초" for x in shots))
    print(f"예상 비용: 약 {cost:.2f}달러 ({m['res'][res]}달러 x {args.duration}초)")
    if not args.yes:
        print("\n아직 만들지 않았습니다. 사용자가 비용을 승인하면 같은 명령에 --yes 를 붙여 실행하세요.")
        return

    c.load_env()
    key = c.require_key("FAL_KEY")
    os.environ.setdefault("FAL_KEY", key)
    c.enforce_budget(args.out, cost)

    print("이미지를 올리는 중...")
    payload = {}
    if prompt:
        payload["prompt"] = prompt
    if shots:
        payload["multi_prompt"] = shots
    if first:
        payload[m["first"]] = upload(first[0])
    if last:
        payload[m["last"]] = upload(last[0])
    if middle:
        payload[m["middle"]] = [upload(p) for p in middle]
    if refs:
        payload[m["refs"]] = [upload(p) for p in refs]
    if not shots:
        payload["duration"] = str(args.duration) if kind == "str" else args.duration
    payload["resolution"] = res
    if args.aspect:
        payload["aspect_ratio"] = args.aspect
    if m.get("audio"):
        payload[m["audio"]] = not args.no_audio
    if args.return_last_frame and m.get("last_frame"):
        payload["return_last_frame"] = True
    if args.extra:
        payload.update(json.loads(args.extra))

    sub = c.http_json(
        "POST",
        QUEUE + m["endpoint"],
        headers={
            **auth(key),
            # 생성된 파일을 fal 저장소에 7일만 두도록 요청
            "X-Fal-Object-Lifecycle-Preference": json.dumps({"expiration_duration_seconds": 604800}),
        },
        body=payload,
        timeout=120,
    )
    out = Path(args.out)
    job_json = str(out.with_suffix(".json"))
    shown = {k: ("<이미지 데이터>" if isinstance(v, str) and v.startswith("data:") else v) for k, v in payload.items()}
    job = {
        "model": args.model,
        "endpoint": m["endpoint"],
        "created": datetime.now().isoformat(timespec="seconds"),
        "request_id": sub.get("request_id"),
        "status_url": sub.get("status_url"),
        "response_url": sub.get("response_url"),
        "inputs": {"first": [str(p) for p in first], "last": [str(p) for p in last],
                   "middle": [str(p) for p in middle], "refs": [str(p) for p in refs]},
        "payload": shown,
        "estimated_cost_usd": round(cost, 3),
        "out": str(out),
        "status": "submitted",
    }
    if not job["status_url"] or not job["response_url"]:
        c.die("작업 접수 응답이 이상합니다: " + json.dumps(sub, ensure_ascii=False)[:1000])
    c.save_json(job_json, job)
    job["_json"] = job_json
    # 접수된 순간 과금 대상이 되므로 바로 기록한다(실패해도 기록은 남김: 보수적으로 계산)
    c.record_spend(out, "fal_video", m["endpoint"], cost, f"{args.duration}s {res} request {job['request_id']}")
    print(f"접수됐습니다 (작업 번호 {job['request_id']}). 몇 분 걸립니다...")
    finish(job, wait_and_fetch(job, key, args.wait))


if __name__ == "__main__":
    main()
