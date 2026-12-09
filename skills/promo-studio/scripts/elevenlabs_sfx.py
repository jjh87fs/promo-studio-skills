"""ElevenLabs Sound Effects로 효과음을 말로 설명해 새로 만든다.
영상 생성 때 함께 나온 소리나 무료 효과음(HyperFrames media-use)으로 안 되는 소리에만 쓴다.

--yes 없이 실행하면 예상 비용만 보여 주고 끝난다(돈이 들지 않는다).

예시:
  python elevenlabs_sfx.py --prompt "a small ball of yarn rolling across a wooden floor, soft and close" \
      --duration 2 --variants 2 --out <프로젝트>/06_편집/sfx/yarn_roll.mp3
  (비용 확인 뒤) 같은 명령 끝에 --yes
  -> yarn_roll_1.mp3, yarn_roll_2.mp3 (variants가 1이면 yarn_roll.mp3)

키: ELEVENLABS_API_KEY (작업 폴더 .env 또는 PROMO_SECRETS_DIR)
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common as c  # noqa: E402

URL = "https://api.elevenlabs.io/v1/sound-generation"
MODELS = ["eleven_text_to_sound_v3", "eleven_text_to_sound_v2"]  # v2는 2027-03-01 종료 예정
PRICE_PER_SEC = 0.12 / 60  # API 정가 1분 0.12달러 (2026-12 확인). 요금제 크레딧으로 빠질 수도 있다
FORMATS = ["mp3_44100_128", "wav_48000", "mp3_44100_192", "wav_44100"]


def generate(key, body, fmt):
    req = urllib.request.Request(
        f"{URL}?output_format={fmt}", data=json.dumps(body).encode("utf-8"),
        headers={"xi-api-key": key, "Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            return resp.read()
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:2000]
        hint = ""
        if e.code in (401, 403):
            hint = "\n키가 틀렸거나, 이 키에 Sound Effects 권한이 없습니다. elevenlabs.io에서 키 권한을 확인하세요."
        elif "format" in detail.lower() or "tier" in detail.lower():
            hint = "\n이 소리 형식은 요금제가 높아야 합니다. --format mp3_44100_128 로 다시 하세요."
        c.die(f"ElevenLabs가 요청을 거절했습니다 (HTTP {e.code}).\n{detail}{hint}")
    except urllib.error.URLError as e:
        c.die(f"인터넷 연결에 실패했습니다: {e.reason}\nClaude Code나 Codex가 네트워크 사용 승인을 물으면 승인해 주세요.")


def main():
    c.setup_console()
    ap = argparse.ArgumentParser(description="ElevenLabs 효과음 생성")
    ap.add_argument("--prompt", help="소리 설명 (영어 권장: 무엇이, 어디서, 어떻게, 가깝게/멀리)")
    ap.add_argument("--prompt-file")
    ap.add_argument("--duration", type=float, required=True, help="초 (0.5～30). 컷에서 쓸 길이보다 조금 길게")
    ap.add_argument("--influence", type=float, default=0.3, help="0～1. 높을수록 설명을 그대로 따르고 덜 다양하다 (기본 0.3)")
    ap.add_argument("--loop", action="store_true", help="끊김 없이 반복되는 소리 (바람, 빗소리 같은 배경음)")
    ap.add_argument("--variants", type=int, default=1, help="같은 설명으로 몇 개 만들지 (1～4). 들어 보고 고른다")
    ap.add_argument("--model", default=MODELS[0], choices=MODELS)
    ap.add_argument("--format", default=FORMATS[0], choices=FORMATS,
                    help="기본 mp3. wav_48000은 반복 없는 소리만, wav_44100과 mp3 192는 높은 요금제 필요")
    ap.add_argument("--out", required=True, help="저장 경로 (.mp3 또는 .wav)")
    ap.add_argument("--yes", action="store_true", help="비용을 확인했고 실제로 생성한다")
    args = ap.parse_args()

    prompt = c.read_prompt(args)
    if not prompt:
        c.die("--prompt 또는 --prompt-file 로 소리 설명을 주세요.")
    if not 0.5 <= args.duration <= 30:
        c.die("길이는 0.5～30초입니다.")
    if not 0 <= args.influence <= 1:
        c.die("--influence는 0～1입니다.")
    if not 1 <= args.variants <= 4:
        c.die("--variants는 1～4입니다.")

    out = Path(args.out)
    ext = ".wav" if args.format.startswith("wav") else ".mp3"
    if out.suffix.lower() != ext:
        out = out.with_suffix(ext)
    outs = [out] if args.variants == 1 else [out.with_name(f"{out.stem}_{i}{ext}") for i in range(1, args.variants + 1)]
    cost = PRICE_PER_SEC * args.duration * args.variants
    print(f"모델: {args.model}")
    print(f"소리: {prompt}")
    print(f"길이 {args.duration:g}초 x {args.variants}개" + (", 반복 소리" if args.loop else "") + f", 형식 {args.format}")
    print(f"예상 비용: 약 {cost:.3f}달러 (1초 {PRICE_PER_SEC:.4f}달러. 요금제 크레딧으로 빠지면 1초 40크레딧)")
    if not args.yes:
        print("\n아직 만들지 않았습니다. 사용자가 비용을 승인하면 같은 명령에 --yes 를 붙여 실행하세요.")
        return

    c.load_env()
    key = c.require_key("ELEVENLABS_API_KEY")
    c.enforce_budget(out, cost)

    body = {"text": prompt, "duration_seconds": args.duration, "prompt_influence": args.influence,
            "model_id": args.model}
    if args.loop:
        body["loop"] = True
    out.parent.mkdir(parents=True, exist_ok=True)
    for p in outs:
        data = generate(key, body, args.format)
        if len(data) < 1000:
            c.die(f"받은 소리가 너무 작습니다({len(data)}바이트). 응답: {data[:300]!r}")
        p.write_bytes(data)
        c.record_spend(p, "elevenlabs_sfx", args.model, PRICE_PER_SEC * args.duration,
                       f"{args.duration:g}s {prompt[:60]}")
        print(f"저장: {p}")
    print("\n에이전트는 소리를 듣지 못합니다. 파일을 사용자에게 들려 주고 고르게 하세요.")


if __name__ == "__main__":
    main()
