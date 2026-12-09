---
name: promo-image-gpt
description: GPT Image 2.6(OpenAI)으로 홍보 영상 키프레임과 기준 이미지를 만들 때의 프롬프트 설계와 실행 방법. 실물 제품 사진을 편집해 제품은 그대로 두고 장면만 바꾸기, 참고 이미지 역할 지정, 고정 블록 붙이기, 비율과 크기, 비용. promo-studio의 키프레임 단계에서 GPT Image를 골랐을 때, 또는 "GPT 이미지로 키프레임", "gpt-image" 요청에 쓴다.
---

# GPT Image 2.6 키프레임

2026-12-09 OpenAI 공식 문서(Images API, 이미지 프롬프트 안내)와 Codex 공식 `imagegen` 스킬, 실제 30초 광고 제작 경험 기준.

스크립트는 promo-studio 스킬의 `scripts/gpt_image.py`다. 아래 `$PS`는 promo-studio 스킬 폴더(이 스킬 폴더 옆의 `promo-studio`).

## 사실

| 항목 | API (`gpt_image.py`) | Codex 내장 `$imagegen` (Codex에서만) |
|---|---|---|
| 키 | `OPENAI_API_KEY` | 없음. ChatGPT 유료 구독 |
| 모델 | `gpt-image-2.6-sunburst`(디테일, 편집 정확도, 기본) / `gpt-image-2.6-flare`(빠름, 시안) | `gpt-image-2` |
| 참고 이미지 | 최대 16장. 넣은 순서가 Image 1, 2… | 먼저 `view_image`로 열어 대화에 보이게 한 뒤 |
| 크기 | 16의 배수: 9:16 1088x1920, 16:9 1920x1088, 1:1 1024x1024, 4:5 1024x1280 | 프롬프트로 요청(정확한 픽셀은 보장 안 됨) |
| 비용 | 1088x1920 high 장당 약 0.04달러 + 참고 이미지 장당 약 0.03달러(추정) | 구독 사용량을 3～5배 빨리 씀 |
| 저장 | 지정한 경로, 지출 자동 기록 | `~/.codex/generated_images/`에 저장됨. 프로젝트로 복사하고 이름을 바꾼다 |

## 실행

```
python3 $PS/scripts/gpt_image.py \
  --ref <프로젝트>/03_키프레임/K0_캐릭터기준.png --ref <프로젝트>/01_소재/머그.png \
  --prompt-file <프로젝트>/03_키프레임/prompts/K3.txt --aspect 16:9 --quality high \
  --out <프로젝트>/03_키프레임/K3.png
```
`--yes` 없이 먼저 돌려 비용을 보고, 승인 뒤 `--yes`. 시안은 `--quality low` 또는 `--model gpt-image-2.6-flare`. 투명 배경은 `--background transparent`.

서로 참고하지 않는 키프레임은 동시에 만든다(4장 안팎). 한 장에 1～3분 걸린다.

## 프롬프트 틀

컷 지시 문단을 쓰고, 그 아래에 고정 블록(promo-studio의 3단계)을 이어 붙인다.

```
<이미지 역할: 번호마다 한 문장>
<컷 지시: 무엇이, 어디에, 어떤 자세로, 화면의 몇 %, 어디에 놓이는지>
<지킬 것 / 바꿀 것>

<char_*.txt>
<product_*.txt>
<style.txt>
```

예 (캐릭터 기준 이미지 K0):
```
Character master still. Image 1 is ONLY a glaze colour reference, do not show the mug.
One cat sits alone in a snowy birch clearing, three-quarter view turned about 45 degrees
so its face and the red knitted scarf are clearly readable, looking at camera.
Camera at cat eye level, whole body, cat about 60% of frame height, centred.
<CHARACTER 블록> <STYLE 블록>
```

예 (같은 카메라로 이어지는 컷):
```
Image 1 is the character master, keep the cat and scarf identical.
Image 2 is the previous frame: keep camera, place, pine tree and framing.
The cat has sprung STRAIGHT UP vertically directly above where it sat...
```

## 제품이 크게 나오는 컷: 실물 사진 편집 방식

제품을 새로 그리게 하면 손잡이가 커지고 몸통 비율이 바뀐다(실제 제작에서 5컷이 그랬다). **실물 사진을 Image 1(편집 대상)으로 넣고 제품은 그대로 둔 채 주변만 바꾼다.**
```
Image 1 is the real product photo and the edit target. Keep the mug exactly as it is:
same shape, proportions, handle, glaze and speckles. Do not redraw it.
Change only the surroundings: place the mug on a snow-covered tree stump, centred,
the mug about 35% of frame width, a thin curl of steam rising. Image 2 is the character
master: add one cat sitting beside the mug, front paws together, looking at camera.
<STYLE 블록>
```
결과에서 제품 비율을 재서 원본과 비교한다(product 블록의 퍼센트). 맞으면 같은 방식으로 나머지 제품 컷을 만든다.

## 공식 규칙

- 결과를 정의한다: 무엇에 쓸 이미지인지, 구도, 비율, 놓을 위치.
- 바꿀 것과 지킬 것을 나눈다: "change only X", 지킬 것 목록.
- 참고 이미지마다 번호와 역할(대상, 캐릭터, 스타일, 앞 프레임).
- 한 번에 하나씩 고친다. 앞 결과를 다음 편집의 입력으로 넣고, 지킬 것 목록을 매번 다시 쓴다.
- 여러 장에 걸쳐 같은 캐릭터를 유지하기 어렵다고 공식 문서가 밝힌다. 매 컷 기준 이미지를 다시 넣는다.
- 글자, 로고를 만들지 않는다: "No text, no letters, no logo, no watermark." 로고는 편집 단계에서.

## 자주 생기는 문제

| 문제 | 고치는 법 |
|---|---|
| 화면 전체가 보랏빛이나 너무 매끈함 | style 블록에 "neutral grey-ivory whites, no lavender cast", "clearly visible film grain" |
| 덧붙은 옷이나 장식(조끼 등) | 컷 지시에 "absolutely NO vest, NO clothing other than the scarf" |
| 동작 방향이 틀림(위로가 아니라 앞으로) | "STRAIGHT UP vertically directly above where it stood", 화면 배치(위, 가운데, 아래)를 적는다 |
| 무리의 수가 컷마다 다름 | "exactly FIVE" + 배치("one straight evenly spaced row") |
| 무리가 복사한 것처럼 똑같음 | "slight natural differences in step phase and head height" |
| 소품이 떠 있음(목도리) | 블록에 "wrapped snugly around the neck" 같은 닿는 곳 |
| 변신이 지나침 | 중간 상태를 구체적으로: "still clearly a lump of clay: a rough cylinder rising on the wheel, no handle yet..." |

## Codex 내장 `$imagegen`으로 만들 때

1. 참고 이미지를 `view_image`로 하나씩 연다(경로만 말하면 편집에 쓰지 못한다).
2. 위 틀로 프롬프트를 쓰고 `$imagegen`. 장면 하나에 한 번.
3. 결과를 `03_키프레임/K3.png`로 복사, 프롬프트를 `prompts/K3.txt`로 저장.
4. `spend.jsonl`에 `{"tool": "codex-imagegen", "usd": 0, "note": "구독 사용량"}` 한 줄.
