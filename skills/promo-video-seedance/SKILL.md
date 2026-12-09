---
name: promo-video-seedance
description: Seedance 2.5 Flash와 2.0 mini(fal.ai)로 키프레임을 영상 클립으로 만들 때의 프롬프트 설계와 실행 방법. 자료 역할, 한 문장 요약, 1초 단위 시간표, 끝 상태, 마지막 프레임 이어 붙이기, 실제 얼굴 제한, 비용. promo-studio의 영상 단계에서 Seedance를 골랐을 때, 또는 "시댄스로 영상", "seedance" 요청에 쓴다.
---

# Seedance 클립

BytePlus 공식 "Dreamina Seedance 2.5 series prompt guide"(2026-12-08 갱신)와 초상 자산 안내 기준. smixs와 AtlasCloud 스킬의 Seedance 규칙을 더했다.

스크립트는 promo-studio 스킬의 `scripts/fal_video.py`다. 아래 `$PS`는 promo-studio 스킬 폴더. 키는 `FAL_KEY`.

## 언제 쓰나

- 가장 싸게 움직임을 시험할 때 (`seedance20mini` 480p 5초 약 0.36달러)
- 단계마다 끝 상태가 분명한 동작 (흙덩이가 돈다 → 머그 모양으로 올라온다)
- 마지막 프레임을 받아 다음 컷의 첫 프레임으로 이어 붙일 때

## 사실

| 항목 | 값 |
|---|---|
| 모델 (fal) | `seedance25flash` 4～30초, 480p 0.135 / 720p 0.302달러(1초) / `seedance20mini` 4～15초, 480p 0.072 / 720p 0.155달러(1초) |
| 이미지 | 첫 프레임(`--first`), 끝 프레임(`--last`). 첫/끝 프레임이 비율을 정한다 |
| 소리 | 기본으로 만든다. 끄려면 `--no-audio` |
| 실제 얼굴 | **실제 사람 얼굴이 있는 사진은 넣을 수 없다.** 손만 나오는 사진, AI로 만든 가상 인물, 동물은 된다 |
| 언어 | 영어가 안전하다 |

`python3 $PS/scripts/fal_video.py --list`로 쓸 수 있는 모델과 가격을 본다(2026-12-09 fal 페이지 기준 값).

## 실행

```
python3 $PS/scripts/fal_video.py --model seedance25flash \
  --first <프로젝트>/03_키프레임/K6.png --last <프로젝트>/03_키프레임/K8.png \
  --prompt-file <프로젝트>/04_영상클립/prompts/S6.txt --duration 5 --resolution 720p --no-audio \
  --out <프로젝트>/04_영상클립/S6_a.mp4
```
`--yes` 없이 비용을 보고 승인 뒤 `--yes`. 끊긴 작업은 `--resume <프로젝트>/04_영상클립/S6_a.json`으로 이어 받는다(새로 `--yes`를 붙이면 돈이 두 번 든다).

## 공식 프롬프트 순서

모델을 "영상 제작자"처럼 대한다.
1. **자료 역할:** 어떤 이미지가 무엇인지
2. **한 문장 요약**
3. **자세한 흐름:** 1초 단위 시간표
4. **덧붙임:** 끝까지 유지되는 것(카메라, 장소, 소리, 분위기)

## 프롬프트 틀

```
The first frame is the provided image of a lump of wet clay on a turning potter's wheel.
The last frame is the finished glazed mug in the same place.
Summary: the clay rises and shapes itself into the mug, like elegant stop-motion of real clay.
0-1s: the clay spins; its top begins to open.
1-3s: the walls rise into a straight cylinder; the rim rolls thin.
3-5s: a handle forms on the right, the sage-green glaze spreads over the surface, the wheel stops.
End state: one finished mug stands centred, exactly as in the last frame.
Camera: locked-off static frame throughout. Real clay, natural physics, fine film grain.
Keep the mug's design exactly as in the last frame.
No background music. No subtitles.
```

## 규칙 (공식 안내에서)

- **시간은 1초 단위, 빈 구간 없이.** "0-3s ... 5-6s"처럼 건너뛰지 않는다. 빠른 반복 동작에는 시간을 쓰지 않는다.
- **긍정문으로.** 부정은 자막과 소리에만: "No subtitles", "No BGM; only environmental and action sounds".
- **참고 이미지가 정확하면 다시 묘사하지 말고 "refer to it".** 글과 이미지가 다르면 헷갈린다.
- **단계마다 끝 상태를 쓴다.** 끝 상태가 없으면 흐지부지 끝난다.
- **전환은 시점과 방법을 함께:** "At the 3-second mark, ..."
- 컷이 어색하면: `prohibit rigid cutting, prohibit objects appearing out of thin air`.
- 소리 표기(smixs 경험): 음악 `( )`, 효과음 `< >`, 대사 `{ }`.

## 마지막 프레임 이어 붙이기

`--return-last-frame`으로 마지막 장면 이미지를 받는다. **같은 동작이 끊김 없이 이어질 때만** 다음 컷의 `--first`로 쓴다. 장소나 각도가 바뀌면 따로 키프레임을 만든다. 계속 이어 쓰면 화질과 제품 모양이 조금씩 무너진다.

## 자주 생기는 문제

| 문제 | 고치는 법 |
|---|---|
| 머그 곡면 가장자리가 틀어짐 | 움직임을 줄이고 끝 프레임으로 모양 고정 |
| 끝 상태에 도착 못 함 | 끝 프레임 추가, "End state: ..." |
| 사진이 거절됨 | 실제 얼굴이 있는지 확인. 손만, 또는 가상 인물 |
| 원하지 않는 배경음악 | `--no-audio`, 또는 "No BGM" |
