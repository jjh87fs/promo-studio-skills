"""OpenAI GPT Image(API)로 키프레임 이미지를 만든다. OPENAI_API_KEY가 필요하다.

키 없이 ChatGPT 구독으로 만들고 싶으면 이 스크립트 대신 Codex 내장 이미지 생성($imagegen)을 쓴다
(promo-image-gpt 스킬).

--yes 없이 실행하면 예상 비용만 보여 주고 끝난다(돈이 들지 않는다).

예시:
  python gpt_image.py --ref products/머그/photos/front.jpg --prompt-file projects/<영상>/04_keyframes/s01_gpt.txt \
      --aspect 9:16 --quality high --out projects/<영상>/04_keyframes/s01.png
"""
import argparse
import base64
import os
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common as c  # noqa: E402

BASE = "https://api.openai.com/v1"
MODELS = ["gpt-image-2.6-sunburst", "gpt-image-2.6-flare"]  # sunburst: 디테일과 편집 정확도, flare: 빠름
MAX_REFS = 16
# 크기는 16의 배수여야 한다(1080x1920은 안 됨).
SIZES = {"9:16": "1088x1920", "16:9": "1920x1088", "1:1": "1024x1024", "2:3": "1024x1536", "3:2": "1536x1024", "4:5": "1024x1280"}
# 출력 1장 비용 추정(공식 계산식, 2026-12-09). 1088x1920 기준. 다른 크기는 픽셀 수로 비례 계산.
PRICE_1088x1920 = {"low": 0.019, "medium": 0.034, "high": 0.040, "xhigh": 0.071, "max": 0.159}
REF_COST_GUESS = 0.03  # 참고 이미지 1장당 입력 비용 추정(고해상도로 처리됨)


def estimate(size, quality, n_refs):
    w, h = (int(x) for x in size.split("x"))
    scale = (w * h) / (1088 * 1920)
    return PRICE_1088x1920[quality] * max(scale, 0.5) + REF_COST_GUESS * n_refs


def main():
    c.setup_console()
    ap = argparse.ArgumentParser(description="GPT Image API 키프레임 생성")
    ap.add_argument("--prompt")
    ap.add_argument("--prompt-file")
    ap.add_argument("--ref", action="append", default=[], help="참고 이미지 (순서대로 Image 1, 2...), 최대 16장")
    ap.add_argument("--model", default=MODELS[0], choices=MODELS)
    ap.add_argument("--aspect", default="9:16", choices=list(SIZES))
    ap.add_argument("--quality", default="high", choices=list(PRICE_1088x1920))
    ap.add_argument("--background", choices=["auto", "opaque", "transparent"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--yes", action="store_true", help="비용을 확인했고 실제로 생성한다")
    args = ap.parse_args()

    prompt = c.read_prompt(args)
    if not prompt:
        c.die("--prompt 또는 --prompt-file 로 프롬프트를 주세요.")
    refs = c.check_images(args.ref, MAX_REFS, "참고 이미지")
    out = Path(args.out)
    size = SIZES[args.aspect]
    cost = estimate(size, args.quality, len(refs))

    print(f"모델: {args.model} ({'참고 이미지 편집' if refs else '새로 생성'})")
    print(f"참고 이미지: {len(refs)}장" + "".join(f"\n  Image {i + 1}: {p}" for i, p in enumerate(refs)))
    print(f"크기 {size} ({args.aspect}), 품질 {args.quality}" + (f", 배경 {args.background}" if args.background else ""))
    print(f"예상 비용: 약 {cost:.3f}달러 (추정: 출력 + 참고 이미지 입력)")
    if not args.yes:
        print("\n아직 만들지 않았습니다. 사용자가 비용을 승인하면 같은 명령에 --yes 를 붙여 실행하세요.")
        return

    c.load_env()
    key = c.require_key("OPENAI_API_KEY")
    c.enforce_budget(out, cost)

    body = {"model": args.model, "prompt": prompt, "size": size, "quality": args.quality, "output_format": "png", "n": 1}
    if args.background:
        body["background"] = args.background
    if refs:
        body["images"] = [{"image_url": f"data:{c.mime_of(p)};base64,{c.b64_file(p)}"} for p in refs]
        url = f"{BASE}/images/edits"
    else:
        url = f"{BASE}/images/generations"

    print("생성 중입니다. 복잡하면 2분쯤 걸립니다...")
    resp = c.http_json("POST", url, headers={"Authorization": f"Bearer {key}"}, body=body, timeout=600)
    c.record_spend(out, "gpt_image", args.model, cost, f"{size} {args.quality}")
    data = (resp.get("data") or [{}])[0].get("b64_json")
    if not data:
        c.die("이미지가 오지 않았습니다. 응답: " + str(resp)[:1500])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(base64.b64decode(data))
    c.save_json(
        out.with_suffix(".json"),
        {
            "model": resp.get("model", args.model),
            "created": datetime.now().isoformat(timespec="seconds"),
            "prompt": prompt,
            "refs": [str(p) for p in refs],
            "size": size,
            "quality": args.quality,
            "background": args.background,
            "usage": resp.get("usage"),
            "estimated_cost_usd": round(cost, 3),
        },
    )
    print(f"저장했습니다: {out}")


if __name__ == "__main__":
    main()
