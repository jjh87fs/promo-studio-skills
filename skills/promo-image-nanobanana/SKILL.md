---
name: promo-image-nanobanana
description: Google Nano Banana 3(Gemini 이미지)로 홍보 영상 키프레임과 기준 이미지를 만들 때의 프롬프트 설계와 실행 방법. 참고 이미지 최대 14장으로 캐릭터와 제품 유지, 문장형 프롬프트, 이어 고치기, 투명 배경, 비용. promo-studio의 키프레임 단계에서 Nano Banana를 골랐을 때, 또는 "나노바나나로 키프레임" 요청에 쓴다.
---

# Nano Banana 3 키프레임

2026-12-09 Google 공식 문서 기준. smixs/visual-skills의 Nano Banana 규칙을 3세대에 맞게 고쳤다.

스크립트는 promo-studio 스킬의 `scripts/nb3_image.py`다. 아래 `$PS`는 promo-studio 스킬 폴더.

## 사실

| 항목 | 값 |
|---|---|
| 모델 ID | `gemini-nano-banana-3` (유료 등급, Interactions API) |
| 키 | `GEMINI_API_KEY` (또는 `GOOGLE_API_KEY`) |
| 참고 이미지 | 최대 14장. 사물은 10개, 인물은 4명까지 닮게 유지 |
| 비율 | 9:16, 16:9, 1:1, 4:5, 3:4 등 |
| 해상도와 가격 | 1K 약 0.034, 2K 약 0.05, 4K 약 0.11달러 (생각 토큰 소액 별도) |
| 투명 배경 | `--background transparent` |
| 이어 고치기 | 앞 결과의 id로 `--previous-id` |
| 표시 | 모든 결과에 SynthID와 C2PA |

## 실행

```
python3 $PS/scripts/nb3_image.py \
  --ref <프로젝트>/03_키프레임/K0_캐릭터기준.png --ref <프로젝트>/01_소재/머그.png \
  --prompt-file <프로젝트>/03_키프레임/prompts/K3.txt --aspect 16:9 --size 2K \
  --out <프로젝트>/03_키프레임/K3.png
```
`--yes` 없이 비용을 먼저 보고 승인 뒤 `--yes`. 시안은 `--size 1K`.

## 프롬프트 규칙

- **동사로 시작:** Create, Place, Change.
- **문장으로.** "cool, modern, 4k, cinematic" 같은 단어 나열은 쓰지 않는다.
- **순서:** 비율과 앵글 → 참고 이미지 역할 → 장면(현재형 한 문단) → 빛과 색 → 고정 블록 → 피할 것. 앞부분을 더 따른다.
- **원하는 것을 쓴다.** "사람 없음"보다 "빈 설원".
- **렌즈 숫자는 무시된다.** "shallow depth of field", "close-up at eye level"처럼 결과로.
- **과한 HDR 방지:** `Natural contrast, no HDR look.` 이 모델은 대비와 채도를 올리는 버릇이 있다. 아트필름이면 style 블록의 "soft matte contrast, lifted blacks"를 꼭 넣는다.
- **글자를 만들지 않는다:** `Clean surfaces without signage or writing.`

## 참고 이미지 역할 문장

```
Image 1 is the character master: keep the cat, fur and red scarf identical.
Image 2 is the previous frame: keep the camera position, place and framing.
Image 3 is the real product photo to match exactly. Use only the product, not the photo background.
```
여러 각도 사진을 넣으면 "Images 3-4 define one mug."처럼 하나라고 적는다. 안 적으면 제품이 둘로 늘어난다.

## 프롬프트 예

```
Create a wide 16:9 film still, camera at cat eye level.
Image 1 is the character master: keep the cat identical. Image 2 is the real product photo.
Five cats in red scarves sit in one straight evenly spaced row in a snowy birch clearing,
in strict side profile facing left, mid-step, hooves planted with contact shadows.
The row spans 70% of the frame width; the third cat sits exactly under the lone pine.
<CHARACTER 블록> <STYLE 블록>
Natural contrast, no HDR look. Clean surfaces without signage or writing.
```

제품은 그대로, 주변만 바꾸기:
```
Keep the product from Image 1 exactly unchanged. Replace only the background with <장소>.
Match reflections and contact shadows. <빛의 방향>. No product deformation, no added labels.
```

투명 배경 제품 이미지:
```
Extract the product from Image 1 and isolate it on a fully transparent background.
Keep the product geometry, colors and stitching exactly as in Image 1. Crisp clean edges.
```

## 고치기

- 80% 맞으면 다시 뽑지 말고 `--previous-id`로 **한 번에 하나만**: `Make the background slightly brighter. Keep everything else exactly the same.`
- 이어 고치기는 2～3번까지. 그 이상이면 새로 만든다.
- 제품 모양이 틀렸으면 이어 고치지 말고 새로 만든다. 디테일 사진을 더 넣거나 product 블록에 비율을 숫자로.
