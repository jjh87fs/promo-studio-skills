# 7단계: 편집과 완성

`hyperframes` 스킬을 불러 HyperFrames(HTML을 영상으로 렌더하는 도구) 규칙을 따른다. 조립 전에 `hyperframes-core`, 소리를 넣을 때 `hyperframes-audio`를 읽는다. 자막과 로고는 4단계 마지막 화면 시안 값을 쓰고, 글자 기준은 `hyperframes-creative`의 `typography.md`를 본다.

## 1. 클립 정리 (conform)

컷마다 쓸 구간만 프레임 단위로 자르고, 프레임 속도와 크기를 맞추고, 모든 컷에 같은 필름 입자를 입힌다. 서로 다른 모델과 시점에서 나온 클립이 한 영상처럼 보이게 된다.

`06_편집/edit.json`:
```json
{
  "fps": 24, "width": 1920, "height": 1080, "grain": 5, "lut": null,
  "cuts": [
    {"name": "s1", "clip": "S1_a", "in": 0.2, "frames": 52},
    {"name": "s4", "clip": "S4_c", "in": 0.5, "frames": 72},
    {"name": "s7", "clip": "S7_a", "in": 0.0, "frames": 48, "speed": 1.4},
    {"name": "s9", "clip": "S9_a", "in": 0.1, "frames": 84, "lut": "warm_fix.cube", "audio": 0.7}
  ]
}
```
```
python3 $PS/scripts/conform.py --project <프로젝트>
```
`06_편집/hf/assets/`에 정리된 클립이 생기고, HyperFrames에 붙일 `<video>` 줄이 출력된다.

- `in`과 `frames`는 5단계의 쓸 구간과 6단계의 박자에서 정한다.
- `speed`: 동작이 느리면 1.2～1.5로 당긴다.
- `lut`: 특정 구간의 색을 바로잡는 .cube 파일. 예) 해 뜨는 장면에서 흰 눈이 누렇게 되면, 눈과 하늘의 누런 기만 빼는 LUT를 그 컷들에만. 제품 색이나 강조색처럼 지켜야 할 색이 있으면 그 색은 건드리지 않게 만들고, 바뀐 결과를 사용자에게 알린다. 같은 구도로 이어지는 앞 컷에도 같은 LUT를 줘야 컷 경계가 튀지 않는다.
- 두 클립을 디졸브로 잇는 것처럼 edit.json로 안 되는 것은 FFmpeg 명령을 직접 쓰고 `06_편집/conform_extra.sh`로 남긴다.

## 2. HyperFrames로 조립

`06_편집/hf/`에 HyperFrames 프로젝트를 만든다(hyperframes 스킬의 시작 방법대로). `index.html`의 뼈대:

- 크기와 fps는 브리프 값(`data-width`, `data-height`, `data-fps`)
- 0번 트랙: conform이 출력한 `<video>` 줄들 (`muted`)
- 1번 트랙: 화면 문구. 기획서의 시점에 맞춰 짧게 나타난다. 글꼴 파일은 `assets/`에 넣는다(한글은 필요한 글자만 뽑은 서브셋으로)
- 마지막 화면: `01_소재`의 진짜 로고 파일(투명 PNG나 SVG) + 문구. 4단계 시안과 같은 위치와 크기
- 2번 트랙: 음악 (`data-volume` 0.8 안팎, 끝 `data-fade-out`)
- 3번 트랙: 내레이션(있을 때). 줄마다 `<audio data-audio-group="voiceover">`로 넣고, 시작 시간은 narration.md의 시간. 음악에는 `data-fx-carve='{"enabled":true,"sources":["voiceover"],"strength":0.8}'`를 붙여 말할 때만 목소리 음역을 비켜 주게 한다(hyperframes-audio의 "Voiceover carve"). 그래도 말이 묻히면 말하는 동안 음악 볼륨을 0.3～0.4로 낮춘다(media-use의 mixing.md)
- 자막을 말에 맞출 때: `audio_meta.json`의 단어 시간으로 hyperframes의 `captions.md` 방식대로 만든다. 단어를 고르게 나눠 배치하지 않는다
- 4번 이후 트랙: 효과음. 영상 생성 때 함께 만든 소리를 쓰려면 edit.json의 그 컷에 `"audio": 음량(0～1)`을 넣는다. conform이 영상과 같은 구간, 같은 속도로 소리를 잘라 `<name>_snd.wav`와 `<audio>` 줄을 만든다(대사 컷도 같은 방법). 빠지거나 어색한 소리만 따로 구한다(media-use). 음악보다 작게. 내레이션과 겹치는 효과음은 줄인다
- 효과음을 구하는 순서 (앞에서 해결되면 멈춘다):
  1. **영상 소리:** 위의 `"audio"`. 동작과 시간이 이미 맞아 있다. 돈이 더 들지 않는다
  2. **무료 효과음:** `media-use` 스킬의 sfx(Openverse에서 이름으로 찾기, 없으면 내장 21개). 새로 만들지 않고 찾아 온다. CC BY 소리는 `assets/sfx/CREDITS.md`의 출처를 게시물에 표기한다
  3. **ElevenLabs 생성 (필요할 때만):** 찾아서 없는 소리(예: 털실이 구르는 소리, 흙이 머그로 빚어지는 소리)를 말로 설명해 만든다. `ELEVENLABS_API_KEY`가 있어야 하고 돈이 든다(1초 약 0.002달러). 비용을 보여 주고 승인받은 뒤 `--yes`
     ```
     python3 $PS/scripts/elevenlabs_sfx.py --prompt "a small ball of yarn rolling across a wooden floor, soft and close" \
         --duration 2 --variants 2 --out <프로젝트>/06_편집/sfx/yarn_roll.mp3
     ```
     - 설명은 영어로, 무엇이 / 어디서 / 어떻게 / 가깝게나 멀리를 쓴다. 음악이나 말소리는 넣지 않는다
     - 길이는 컷에서 쓸 길이보다 조금 길게. 바람, 빗소리 같은 배경음은 `--loop`
     - 2개쯤 만들어 사용자가 듣고 고르게 한다(에이전트는 듣지 못한다). 고른 파일을 `hf/assets/`에 넣고 `<audio data-audio-group="sfx">`로 놓는다
     - ElevenLabs 효과음은 로열티 없이 쓸 수 있다고 안내되어 있다. 쓴 요금제와 날짜를 마무리 기록에 남긴다

## 3. 미리보기와 검수

1. hyperframes 스킬의 스냅샷이나 미리보기로 컷 순서, 문구, 로고 위치를 먼저 본다(렌더 전, 빠르다).
2. 렌더한다. 결과가 크면 배포용으로 다시 압축한다.
3. 점검:
   - 길이가 정확한가: `ffprobe`로 초와 프레임 수
   - 소리 크기: `ffmpeg -i final.mp4 -af ebur128 -f null -` 의 Integrated 값. SNS용은 -14 LUFS 안팎
   - 내레이션: 말이 컷 경계에서 잘리지 않는지, 자막과 말의 시간이 맞는지 (자막이 뜨는 프레임과 단어 시간 비교)
   - 컷 경계: 경계 앞뒤 프레임을 뽑아 튀는 곳이 없는지
4. 모델이 직접 검수한다(돈 없음):
   - 화면: 컷마다 프레임을 뽑아 본다(`clip_sheet.py`, 컷 경계 앞뒤). 기획서와 대조해 이야기가 읽히는지, 제품과 캐릭터 규칙이 지켜지는지 본다
   - 소리: `python3 $PS/scripts/audio_check.py <프로젝트>/07_완성/draft.mp4` 로 크기, 찌그러짐 위험, 갑자기 끊기는 곳을 보고, 파형과 주파수 그림으로 음악, 말, 효과음이 겹치는 곳을 찾는다. 내레이션이 있으면 받아쓰기로 대본과 비교한다
   - 들어야만 아는 것은 "직접 확인하실 점"에 시간(초)과 함께 적어 사용자에게 넘긴다
   - Gemini 시청 검수(`gemini_review.py --user-requested`)는 **사용자가 직접 요청했을 때만**. 그때도 지적은 프레임과 측정으로 확인한 뒤에만 고치고, 반영하지 않은 지적은 이유를 말한다

## 4. 검토 지점 ⑥

보여 줄 것:
- 완성본 경로, 크기(해상도, fps, 정확한 길이, 용량, 소리 크기)
- 무엇을 했는지 다섯 줄 안으로 (영상, 편집, 문구, 색, 소리)
- **직접 확인하실 점**: 소리(에이전트는 듣지 못함. 특히 내레이션 발음과 음악과의 크기 균형), 측정으로 찾은 문제와 고친 것, 남은 작은 문제와 시간(초)

묻는다: **"수정할 부분을 시간(초)으로 알려 주세요."** 고칠 것이 없으면 `07_완성/<영상이름>_<길이>초.mp4`로 확정하고 `gates`에 `"⑥"`을 적는다.

## 5. 마무리 기록

`02_기획/기획서.md` 끝에 남긴다: 쓴 모델과 버전, 총비용(`spend.jsonl` 합계), 다시 만든 컷과 이유, 다음에 피할 것. 다음 영상에서 이 기록을 먼저 읽는다.
