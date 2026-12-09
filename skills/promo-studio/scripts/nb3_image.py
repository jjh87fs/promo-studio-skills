"""Nano Banana 3(Gemini API)로 키프레임 이미지를 만든다.

--yes 없이 실행하면 예상 비용만 보여 주고 끝난다(돈이 들지 않는다).

예시:
  python nb3_image.py --ref products/머그/photos/front.jpg --ref products/머그/photos/side.jpg \
      --prompt-file projects/<영상>/04_keyframes/s01.txt \
      --out projects/<영상>/04_keyframes/s01.png
  (비용 확인 뒤) 같은 명령 끝에 --yes
"""
import argparse
import io
import os
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common as c  # noqa: E402

MODEL = "gemini-nano-banana-3"
ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/interactions"
API_REVISION = "2026-05-20"
# 2026-12-09 공식 가격(유료 등급, 장당). 생각 토큰 비용이 조금 더 붙는다.
PRICE = {"1K": 0.0336, "2K": 0.0504, "4K": 0.113, "8K": 0.3402}
ASPECTS = ["1:1", "1:4", "1:8", "2:3", "3:2", "3:4", "4:1", "4:3", "4:5", "5:4", "8:1", "9:16", "16:9", "21:9"]
MAX_REFS = 14  # 사물 10, 인물 4까지 닮게 유지
SAFE_TOTAL_BYTES = 12 * 1024 * 1024


def shrink_if_needed(paths):
    """참고 이미지 합계가 너무 크면 Pillow가 있을 때 긴 변 2048px로 줄인다."""
    total = sum(p.stat().st_size for p in paths)
    if total <= SAFE_TOTAL_BYTES:
        return [(c.mime_of(p), c.b64_file(p)) for p in paths]
    try:
        from PIL import Image
    except ImportError:
        c.die(
            f"참고 이미지 합계가 {total / 1e6:.1f}MB로 큽니다. 사진을 줄이거나 "
            "'pip install pillow'로 Pillow를 설치하면 자동으로 줄입니다."
        )
    import base64

    out = []
    for p in paths:
        img = Image.open(p)
        img = img.convert("RGB")
        img.thumbnail((2048, 2048))
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=90)
        out.append(("image/jpeg", base64.b64encode(buf.getvalue()).decode("ascii")))
    print(f"참고 이미지가 커서 긴 변 2048px로 줄여 보냈습니다 (원본 합계 {total / 1e6:.1f}MB).")
    return out


def find_image(resp):
    """응답에서 마지막 이미지(base64)와 형식을 찾는다."""
    out_img = resp.get("output_image")
    if isinstance(out_img, dict) and out_img.get("data"):
        return out_img["data"], out_img.get("mime_type", "image/png")
    found = []

    def walk(node):
        if isinstance(node, dict):
            mime = str(node.get("mime_type", ""))
            if node.get("data") and (node.get("type") == "image" or mime.startswith("image/")):
                found.append((node["data"], mime or "image/png"))
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    walk(resp)
    return found[-1] if found else (None, None)


def main():
    c.setup_console()
    ap = argparse.ArgumentParser(description="Nano Banana 3 키프레임 생성")
    ap.add_argument("--prompt", help="프롬프트 문장")
    ap.add_argument("--prompt-file", help="프롬프트가 든 텍스트 파일")
    ap.add_argument("--ref", action="append", default=[], help="참고 이미지. 넣은 순서가 Image 1, 2, 3...")
    ap.add_argument("--aspect", default="9:16", choices=ASPECTS, help="화면 비율 (기본 9:16)")
    ap.add_argument("--size", default="2K", choices=list(PRICE), help="해상도 (키프레임은 2K 권장)")
    ap.add_argument("--previous-id", help="앞 결과를 이어서 고칠 때 그 결과의 interaction id")
    ap.add_argument("--background", choices=["auto", "opaque", "transparent"], help="배경. 패키샷은 transparent")
    ap.add_argument("--thinking", choices=["minimal", "medium", "high"], help="생각 수준 (생략하면 기본값)")
    ap.add_argument("--out", required=True, help="저장할 파일 경로 (.png)")
    ap.add_argument("--yes", action="store_true", help="비용을 확인했고 실제로 생성한다")
    args = ap.parse_args()

    prompt = c.read_prompt(args)
    if not prompt:
        c.die("--prompt 또는 --prompt-file 로 프롬프트를 주세요.")
    refs = c.check_images(args.ref, MAX_REFS, "참고 이미지")
    out = Path(args.out)
    cost = PRICE[args.size]

    print(f"모델: {MODEL}")
    print(f"참고 이미지: {len(refs)}장" + ("".join(f"\n  Image {i + 1}: {p}" for i, p in enumerate(refs))))
    print(f"비율 {args.aspect}, 해상도 {args.size}" + (f", 배경 {args.background}" if args.background else ""))
    print(f"예상 비용: 약 {cost:.3f}달러 (생각 토큰 비용 소액 별도)")
    if not args.yes:
        print("\n아직 만들지 않았습니다. 사용자가 비용을 승인하면 같은 명령에 --yes 를 붙여 실행하세요.")
        return

    c.load_env()
    key = c.require_key("GEMINI_API_KEY")
    c.enforce_budget(out, cost)

    parts = [{"type": "image", "mime_type": m, "data": d} for m, d in shrink_if_needed(refs)]
    parts.append({"type": "text", "text": prompt})
    body = {
        "model": MODEL,
        "input": parts,
        "response_format": {
            "type": "image",
            "mime_type": "image/png",
            "aspect_ratio": args.aspect,
            "image_size": args.size,
        },
    }
    if args.background:
        body["response_format"]["background"] = args.background
    if args.previous_id:
        body["previous_interaction_id"] = args.previous_id
    if args.thinking:
        body["generation_config"] = {"thinking_level": args.thinking}

    print("생성 중입니다. 보통 수십 초 걸립니다...")
    timeout = 600 if args.size in ("4K", "8K") else 300
    resp = c.http_json(
        "POST",
        ENDPOINT,
        headers={"x-goog-api-key": key, "Api-Revision": API_REVISION},
        body=body,
        timeout=timeout,
    )

    data, mime = find_image(resp)
    if not data:
        text = resp.get("output_text") or ""
        c.die("이미지가 오지 않았습니다. 모델의 답: " + (text[:1000] or str(resp)[:1000]))
    import base64

    if "jpeg" in (mime or "") and out.suffix.lower() == ".png":
        out = out.with_suffix(".jpg")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(base64.b64decode(data))

    interaction_id = resp.get("id", "")
    c.save_json(
        out.with_suffix(".json"),
        {
            "model": MODEL,
            "created": datetime.now().isoformat(timespec="seconds"),
            "prompt": prompt,
            "refs": [str(p) for p in refs],
            "aspect": args.aspect,
            "size": args.size,
            "background": args.background,
            "previous_id": args.previous_id,
            "interaction_id": interaction_id,
            "estimated_cost_usd": cost,
        },
    )
    c.record_spend(out, "nb3_image", MODEL, cost, args.size)
    print(f"저장했습니다: {out}")
    if interaction_id:
        print(f"이 결과를 이어서 고치려면: --previous-id {interaction_id}")
    if resp.get("output_text"):
        print("모델 메모: " + resp["output_text"][:500])


if __name__ == "__main__":
    main()
