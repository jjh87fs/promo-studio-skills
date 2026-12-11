---
name: promo-music-suno
description: Suno로 홍보 영상 배경음악 시안을 만들고, 사람이 듣고 고르게 하고, 상업 이용이 되는 방식으로 받아 오는 방법. Suno 플러그인(MCP) 도구 사용법, 광고 음악 설명 문구 쓰는 법, 박자와 구성 분석, 유료 회원과 다운로드 조건, 플러그인이 없을 때의 수동 방식. promo-studio의 음악 단계, 또는 "수노로 음악", "배경음악 만들어 줘" 요청에 쓴다.
---

# Suno 배경음악

Suno 공식 플러그인(suno-ai/suno-plugin 0.1.1, `make-a-song` 스킬)과 Suno 약관(2026-09-03 시행) 기준.

## 연결 (처음 한 번)

`install.py`가 Suno 연결(MCP 서버 `suno`, 주소 `https://api.suno.com/mcp`)을 Claude Code와 Codex에 등록해 둔다(`--no-suno`로 뺐다면 아래 "등록"을 직접). **로그인은 저절로 뜨지 않는다.** 사용자가 처음 한 번 해야 한다.

| 환경 | 등록 (install.py가 함) | 로그인 (사용자가 한 번) |
|---|---|---|
| Claude Code | `claude mcp add --transport http --scope user suno https://api.suno.com/mcp` | Claude Code 안에서 `/mcp` → suno → Authenticate → 브라우저에서 Suno 로그인과 승인 |
| Codex | `codex mcp add suno --url https://api.suno.com/mcp` | 터미널에서 `codex mcp login suno` → 브라우저에서 승인. 또는 플러그인 목록의 Suno로 로그인 |

**음악 단계를 시작할 때 먼저 확인한다.**
1. Suno 도구(`account-usage` 등)가 보이면 `account-usage`를 불러 본다. 회원 정보가 오면 연결 끝.
2. 도구가 아예 없으면: 등록이 안 됐거나 등록 뒤 다시 켜지 않은 것이다. 등록 명령을 안내하고, Claude Code나 Codex를 다시 켜 달라고 한다.
3. 인증이 필요하다는 오류면: 위 표의 로그인 방법을 그대로 알려 주고, 끝나면 말해 달라고 한 뒤 기다린다.
4. 사용자가 로그인을 원하지 않거나 계속 안 되면 아래 "수동 방식"으로 간다.

Claude Code의 등록과 "인증 필요" 상태는 확인했다(2026-12-10). 로그인 뒤 실제 곡 생성은 아직 시험하지 않았다. 로그인과 결제는 사용자가 직접 한다. 에이전트는 비밀번호를 받지 않는다.

## 상업 이용 조건 (먼저 확인)

- 광고에 쓰려면 **유료 회원(Pro, Premier)이 만든 곡을 다운로드**해야 한다. 무료 회원 곡은 상업 이용이 안 된다.
- `account-usage`로 회원 등급, 남은 크레딧, 다운로드 가능 여부를 보고 사용자에게 알린다. Free면 멈추고 알린다. 결제는 사용자가 suno.com에서.
- 실제 가수나 곡 이름을 쓰지 않는다. Suno가 막고, 흉내 낸 곡은 저작권 문제가 된다.

## 1. 설명 문구 쓰기

promo-studio의 `05_음악/music_brief.md`(분위기, 빠르기, 구성, 보컬)를 영어 설명 한 문단으로 바꾼다. 한국어 뜻을 함께 보여 주고 승인받는다.

순서: 장르 → 악기 → 빠르기(BPM) → 분위기 → 구성(시간) → 마무리
```
Instrumental cinematic acoustic track for a 30-second winter commercial for a ceramic mug.
Light fingerpicked guitar, glockenspiel and soft cello, 100 BPM, calm and playful.
Rhythmic intro for 9 seconds, sudden quiet breakdown, a big drop at 13 seconds,
a short pause around 19 seconds, then a warm bright finale with a clean ending.
No vocals.
```
- 광고는 문구와 겹치지 않게 연주곡(`instrumental: true`)이 기본.
- 영상 시간표의 정점에 맞춰 구성을 초로 적는다. 정확히 맞지는 않는다. 편집에서 시작 위치로 맞춘다.
- 서로 다른 방향 2개를 준비한다(A, B). 한 번 만들 때 2곡이 나오므로 시안 4곡이 된다.

## 2. 만들기 (크레딧 사용, 승인 필요)

- `audio-create`에 `description`(위 문단)과 `instrumental: true`. **`description`을 쓸 때는 `style`을 따로 보내지 않는다.** 스타일은 설명 안에 넣는다.
- `model`은 사용자가 원할 때만. 이름은 `account-usage`에 나온 것만 쓴다.
- 만들기마다 크레딧이 든다. 단계별이면 만들 때마다, 자동이면 ②에서 승인받은 횟수 안에서.
- 만든 뒤 `audio-wait`에 돌아온 `clip_ids`를 모두 넣어 한 번에 기다린다. `status`가 `streaming`이면 `song_url`로 들을 수 있다.

## 3. 듣고 고르기 돕기 (에이전트는 소리를 듣지 못한다)

- `audio-analysis`: 박자, 빠르기, 조, 구간. 영상 시간표와 나란히 표로 만든다.
- `audio-listen` → `audio-listen-wait`: Suno 음악 에이전트에게 곡의 분위기, 악기, 거슬리는 부분을 묻는다.
- 사용자에게 곡마다 `song_url`, 분석 표, 한 줄 설명을 주고 고르게 한다. 고르는 것은 사람이다.
- 맞는 곡이 없으면 설명 문구를 한 군데만 바꿔 다시 만든다. 세 번 해도 안 맞으면 분위기와 빠르기를 다시 묻는다.
- 마음에 드는데 짧거나 끝이 급하면 `audio-extensions-create`(이어 만들기, 크레딧), 그 뒤 `audio-full-song`.

## 4. 받기와 기록

1. `audio-download`로 고른 곡을 WAV(없으면 MP3)로 받는다. `requires_credit`이 오면 사용자에게 묻고 `confirm: true`로 다시.
2. 파일을 `<프로젝트>/05_음악/music.wav`로 둔다.
3. `05_음악/music_brief.md` 끝에 상업 이용 근거를 남긴다:
   ```
   - 곡 제목, Suno 주소: ...
   - 다운로드한 날: 2026-12-10
   - 그때 회원 등급: Pro
   ```
4. 공개 설정(`audio-settings`)은 사용자가 원할 때만 바꾼다.

## 수동 방식 (플러그인이 없거나 연결이 안 될 때)

사용자가 Suno 웹에서 브라우저 자동 조작을 고르면 `promo-web-subscription` 스킬의 "웹 자동" 순서로 suno.com에서 만들고, 받은 곡은 `collect_downloads.py take --kind audio`로 가져온다. 아래는 사용자가 직접 만들 때다.

1. 1번처럼 설명 문구를 만들어 준다. Suno 웹에서는 Custom 모드의 Style 칸에 장르, 악기, BPM, 분위기를 쉼표로(6～10개 묶음), Instrumental을 켠다.
2. 사용자가 suno.com에서 만들고, 듣고, 다운로드 버튼으로 받는다. 화면 녹음이나 외부 다운로더는 약관 위반이다.
3. 받은 파일을 `05_음악/`에 넣고 알려 주면, 에이전트가 박자를 분석하고(promo-studio의 `beats.py`) 기록을 남긴다.

## 갖고 있는 곡을 쓸 때

사용자가 곡 폴더를 주면 박자와 소리 크기를 분석해(`beats.py`) 영상 시간표에 맞는 곡과 시작 위치를 추천한다. 사용 권리(직접 만든 곡, 구매한 라이선스)를 묻고 기록한다.
