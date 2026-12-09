---
name: promo-video-kling
description: Kling 4(fal.ai)로 키프레임을 영상 클립으로 만들 때의 프롬프트 설계와 실행 방법. 이미지는 구도와 프롬프트는 움직임, 키프레임 순서와 사건 순서 맞추기, 중간 키프레임, 장면별 길이(multi_prompt), 참고 이미지 방식, 습관과 대처, 비용. promo-studio의 영상 단계에서 Kling을 골랐을 때, 또는 "클링으로 영상", "kling" 요청에 쓴다.
---

# Kling 4 클립

Kling 공식 4.0 사용자 안내(2026-11-04), 키프레임 안내 블로그(2026-09-30), fal 모델 페이지 기준. vargHQ와 smixs 스킬의 Kling 경험 규칙을 더했다.

스크립트는 promo-studio 스킬의 `scripts/fal_video.py`다. 아래 `$PS`는 promo-studio 스킬 폴더. 키는 `FAL_KEY`.

## 언제 쓰나

- 제품 디테일, 로고가 보여야 하는 컷, 손이 제품을 다루는 컷
- 키프레임 여러 장을 **순서대로** 지나가게 할 때 (중간 키프레임 최대 8장)
- 15～30초를 장면별 길이를 정해 한 번에 만들 때 (`--shots`)

## 사실

| 항목 | 값 |
|---|---|
| 길이 | 3～30초, 1초 단위 |
| 1초 가격 (fal) | 720p 0.157 / 1080p 0.235 / 4k 0.549달러 |
| `kling4` (image-to-video) | 첫 프레임 필수, 끝 프레임, 중간 키프레임 최대 8장. 비율 설정 없음: 첫 키프레임 비율을 따름 |
| `kling4-ref` (reference-to-video) | 참고 이미지 최대 10장(@Image1…), 비율 지정 가능, 첫/중간/끝 프레임도 가능. 모두 합해 10장 |
| 장면별 지정 | `--shots`: `[{prompt, duration}]`, 전체 길이 = 장면 길이 합 |
| 금지 설정 | 네거티브 칸 없음. 공식 안내: 부정문은 오류를 늘린다. "no subtitles", "no background music" 정도만 |

## 실행

```
python3 $PS/scripts/fal_video.py --model kling4 \
  --first <프로젝트>/03_키프레임/K10.png --last <프로젝트>/03_키프레임/K10e.png \
  --prompt-file <프로젝트>/04_영상클립/prompts/S8.txt --duration 5 --resolution 1080p \
  --out <프로젝트>/04_영상클립/S8_a.mp4
```
중간 키프레임: `--middle K.png`를 순서대로 여러 번. 여러 장면: `--shots <파일>.json`. `--yes` 없이 비용을 먼저 본다. 끊긴 작업은 `--resume <실행기록>.json`.

## 핵심 원칙

1. **이미지가 구도, 프롬프트는 움직임.** 키프레임 2～4장 + 1～4문장이 가장 잘 된다.
2. **모든 이미지에 역할을 준다.**
3. **프롬프트의 사건 순서 = 키프레임 순서.**
4. **추상어 대신 묘사.** "Premium look" 대신 빛, 재질, 동작.
5. **두 키프레임의 카메라 위치를 같게.** 다르면 없는 카메라 이동을 지어낸다.

## 프롬프트 틀

공식 공식: 대상 + 동작 + 장소 + 카메라 + 빛 + 속도 + 소리

한 컷 (첫/끝 프레임):
```
Preserve the ceramic mug's shape, glaze, speckles and handle exactly.
One continuous shot, no cuts. Locked-off camera.
The cat steps in from the right, sniffs the rising steam and sits down beside the mug;
the steam curls once and settles. Soft winter morning light, snow grains drifting.
Real speed, natural motion blur. Fine 65mm film grain, soft matte contrast.
Ends with the cat sitting still beside the mug, facing camera.
No subtitles, no background music.
```

여러 장면 (`--shots`):
```json
[
  {"prompt": "Extreme wide: five cats in red scarves walk left across the snowy clearing. Locked-off camera.", "duration": 4},
  {"prompt": "Frontal close-up: the lead cat stares into camera, snowflakes on its whiskers. Static.", "duration": 3},
  {"prompt": "Rear view: the cat sways its tail left and right, the scarf ends swinging. Static.", "duration": 3}
]
```
- 장면마다 화면 크기가 달라야 컷이 산다.
- 장소가 바뀌면 따로 생성한다.
- 모든 장면에 같은 이름을 똑같이 쓴다("the ceramic mug", "the lead cat").

참고 이미지 방식 (`kling4-ref`):
```
@Image1 defines the mug; preserve its shape, glaze and handle.
@Image2 defines the cat character; keep it identical.
Use @Image3 as the first frame.
0-3s: ... 3-6s: ... 6s-end: ...
No subtitles, no background music.
```

## 카메라 말 (공식 안내에 나온 것)

push-in, pull-out, pan, tracking, orbit, whip pan, handheld, gimbal, lateral tracking, locked-off(static), extreme long shot

## Kling의 습관과 대처

| 습관 | 대처 |
|---|---|
| 기본이 느린 화면 | `Real speed, natural motion blur.` 원하면 slow motion을 따로 적는다 |
| 스스로 컷을 나눔 | `One continuous shot, no cuts.` + 키프레임 하나 |
| 렌즈 느낌을 바꿈 | 키프레임과 프롬프트에 같은 질감 문장 |
| 첫 1초가 흔들림 | 생성 길이를 1초 늘리고 편집에서 잘라 낸다 |
| 제품이 돌며 디테일이 뭉개짐 | 360도 회전 금지. 옆으로 살짝, 또는 다가가기만 |
| 짐작으로 쓴 재질을 그대로 따름 | 부속은 "exactly as in @Image1"로 사진을 가리킨다 |
