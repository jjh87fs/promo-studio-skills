---
name: promo-video-omni
description: Gemini Omni 1.2 Flash로 키프레임을 영상 클립으로 만들 때의 프롬프트 설계와 실행 방법. 첫 프레임과 끝 프레임 잇기, 한 컷 지정, 시간표 동작, 말로 고치기와 이어 만들기, 해상도별 비용, 자주 생기는 문제. promo-studio의 영상 단계에서 Omni를 골랐을 때, 또는 "제미나이 옴니로 영상", "omni" 요청에 쓴다.
---

# Gemini Omni 1.2 Flash 클립

2026-12-09 Google 공식 문서(aistudio.google.com/docs/omni)와 실제 30초 광고 제작 경험(12컷, 1080p) 기준.

스크립트는 promo-studio 스킬의 `scripts/omni_video.py`다. 아래 `$PS`는 promo-studio 스킬 폴더.

## 언제 쓰나

- Gemini 키 하나로 이미지와 영상을 모두 할 때
- 첫 프레임과 끝 프레임 사이를 정확히 이어야 할 때(점프, 변신, 제품 완성)
- 싸게 여러 번 시도할 때, 효과음까지 한 번에, 영상을 말로 고치거나 이어 만들 때

## 사실

| 항목 | 값 |
|---|---|
| 모델 ID | `gemini-omni-1.2-flash` (Interactions API) |
| 길이 | 3～15초. 첫+끝 프레임이면 3～10초 |
| 비율 | 9:16, 16:9 (기본 16:9이므로 세로는 꼭 지정) |
| 1초 가격 | 360p 0.023 / 720p 0.07 / 1080p 0.104 / 4k 0.209달러 (소리 포함, 1080p 이상은 업스케일) |
| 이미지 | 첫 프레임, 끝 프레임, 또는 참고 이미지 최대 6장 |
| 이어 만들기 | 앞 결과 id로 3～10초씩, 합계 30초까지 |
| 언어 | 영어 프롬프트 |
| 제한 | 알아볼 수 있는 실제 인물 사진 불가. 네거티브 칸 없음(프롬프트에 "No ...") |
| 데이터 | 유료 등급 입력은 학습에 쓰지 않음. SynthID 워터마크 |

## 실행

```
python3 $PS/scripts/omni_video.py \
  --first <프로젝트>/03_키프레임/K4.png --last <프로젝트>/03_키프레임/K5.png \
  --prompt-file <프로젝트>/04_영상클립/prompts/S4.txt --duration 5 --aspect 16:9 --resolution 1080p \
  --out <프로젝트>/04_영상클립/S4_a.mp4
```
`--yes` 없이 비용을 보고 승인 뒤 `--yes`. 시험은 `--resolution 360p`. 한 컷에 2～5분.

동시에 4개씩 돌린다. Claude Code는 Bash `run_in_background`, 셸은 `&`와 `wait`.

## 가장 중요한 습관: 기본이 "여러 컷"

Omni는 아무 말 없으면 스스로 컷을 나눠 이야기를 만든다. 한 컷이면 매번 쓴다: `One single continuous shot, no cuts.`

## 프롬프트 틀

```
[이미지 역할] The video begins exactly on the provided image.
   (끝 프레임이 있으면) The video starts exactly on the first provided image and ends exactly on the second provided image.
[카메라] Locked-off camera. (또는 움직임 하나: The camera moves from a medium shot to a close-up of the handle.)
[동작] 주된 동작 하나, 원인과 결과. 어려우면 시간표:
   [0-1.2s] ... [1.2-2.2s] ... [2.2-4s] ...
[끝 상태] Ends with ... (끝 프레임이 없을 때)
[공통 꼬리] 스타일 한 줄 + 줄임 블록 + 금지 + 소리
```

예 (점프 컷, 첫+끝 프레임, 5초):
```
The video starts exactly on the first provided image and ends exactly on the second provided image.
Locked-off camera. [0-1.2s] The cat crouches lower, tail twitching, eyes fixed on the yarn ball above.
[1.2-2.2s] It springs straight up and swats the yarn ball with one front paw; the ball flies up
and to the right, unspooling a red thread, powder snow bursting below.
[2.2-5s] Slow motion: the cat floats, paws tucked, the yarn ball arcs up and leaves the frame at the top right.
There is only one yarn ball; once it leaves the frame it does not come back.
Art-house 65mm film, calm, quiet, real photographic motion, natural physics, fine grain.
One single continuous shot, no cuts, no zoom. The cat has exactly four legs; the red scarf stays around its neck.
No morphing, no extra limbs, no new objects, no text, no people. Colours stay as in the frames.
Audio: one soft thump, snow burst, then silence. No music, no speech.
```

- `<FIRST_FRAME>` 같은 제어 문자열을 쓰지 않는다.
- "make it move"처럼 흐리게 쓰지 않는다. 카메라, 피사체 동작, 주변 효과를 구체적으로.
- 첫 화면이 키프레임과 다르면 `--task image_to_video`를 붙인다.

## 고치기와 이어 만들기

- 고치기: `--previous-id <id> --prompt "Make the jump higher. Keep everything else the same."` 짧을수록 좋다.
- 이어 만들기: `--previous-id <id> --prompt "The scene continues: ..." --duration 5`. 결과는 앞 영상 전체가 담긴 새 파일(최대 30초).
- id는 실행 기록(.json)에 남는다.

## 자주 생기는 문제

| 문제 | 고치는 법 |
|---|---|
| 한 컷인데 컷이 생김 | `One single continuous shot, no cuts.`를 맨 앞으로 |
| 물건이 한 프레임 만에 사라짐 | 사라지는 경로를 시간표로 ("뒷발을 차올려 벗겨지고, 위로 날아가 머리 위에 뜬다") |
| 첫 화면이 키프레임과 다름 | 이미지 역할 문장 확인 → `--task image_to_video` |
| 끝 프레임에 도착 못 함 | 길이를 1초 늘리거나 중간 키프레임으로 두 컷으로 나눔 |
| 카메라가 거의 안 움직임 | 시작과 끝 화면 크기를 적는다("from a medium shot to a close-up") |
| 컷 시작에 제품이 기울어 있음 | 편집에서 시작점을 당긴다(쓸 구간) |
| 말소리, 음악, 글자가 생김 | `No speech. No music. No on-screen text.` |
| 429 요청 과다 | 동시에 4개 이하로. 스크립트가 잠시 뒤 다시 시도한다 |
