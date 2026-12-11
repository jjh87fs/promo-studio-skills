# 홍보 영상 스킬 세트 (promo)

제품 사진, 로고, 영상 컨셉을 주면 에이전트가 인터뷰하며 기획, 키프레임, 영상, 음악, 편집까지 만든다. 단계마다 결과를 보여 주고 사용자가 검토, 선택한 뒤 다음으로 간다. Claude Code와 Codex에서 똑같이 쓴다.

실제 30초 광고를 만든 과정을 스킬로 옮겼다. 생성 스크립트와 모델별 프롬프트 문서는 이전 판에서 실제 API로 시험한 것을 고쳐 썼다.

## 스킬 8개

| 스킬 | 하는 일 |
|---|---|
| `promo-studio` | 중심. 인터뷰, 기획, 검토 지점, 단계 진행, 스크립트 모음 |
| `promo-image-gpt` | GPT Image 2.6 키프레임 프롬프트와 실행 |
| `promo-image-nanobanana` | Nano Banana 3 키프레임 프롬프트와 실행 |
| `promo-video-omni` | Gemini Omni 1.2 Flash 영상 프롬프트와 실행 |
| `promo-video-seedance` | Seedance 2.5 / 2.0 mini 영상 프롬프트와 실행 (fal) |
| `promo-video-kling` | Kling 4 영상 프롬프트와 실행 (fal) |
| `promo-music-suno` | Suno 음악 시안, 고르기, 상업 이용 기록 |
| `promo-web-subscription` | 키 없이 구독 계정으로 웹에서 생성 (브라우저 자동 조작 또는 직접), 다운로드 가져오기 |

**역할 나누기.** 이야기를 짜고 주어진 길이를 장면으로 채우고 빠진 값을 정하는 판단은 모델이 직접 한다. promo 스킬은 무엇을 정해야 하는지와 확인 기준을 주고, HyperFrames 스킬은 기획, 음악, 편집의 형식과 화면 기준을 준다.

## 흐름과 검토 지점

| 단계 | 내용 | 검토 지점 (사용자가 고름) |
|---|---|---|
| 0 준비 | 준비 점검, 키, 프로젝트 폴더, 모델, 진행 방식 | |
| 1 인터뷰 | 받은 소재 정리, 첫 질문으로 기획 방식(완전히 맡기기, 스토리 제안받기, 내 스토리 넣기), 빠진 기본 정보만 묻기(비율, 길이, 채널, 문구, 음악...), "알아서"는 모델이 정함 | ① 기본 정보 |
| 2 기획 | 맡기기: 영상미, 재미, 음악까지 모델이 채운 기획 하나 / 제안받기: 스토리 3안 / 내 스토리: 원안과 발전안. 샷 목록, 예산 | ② 안 선택, 예산 |
| 3 고정 블록 | 스타일, 캐릭터, 제품(잰 비율) 문단 | |
| 4 키프레임 | 기준 이미지 → 키프레임 → 실물 대조 → 콘티 시트 | ③ 다시 만들 컷, 영상 진행 여부 |
| 5 영상 | 모델별 프롬프트, 동시 생성, 프레임 검수, 다시 만들기 | ④ 다시 만들 컷, 음악 진행 여부 |
| 6 소리 | 내레이션(있으면): 대본, 목소리 시안, 녹음, 길이에 맞춰 컷 조정. 음악: Suno 시안 2방향 4곡, 박자 분석 | ⑤ 곡과 목소리 선택 |
| 7 편집 | 클립 정리(24fps, 입자, LUT) → HyperFrames 조립 → 검수 → 렌더 | ⑥ 수정할 시간(초), 최종 |

진행 방식: **단계별**(①～⑥과 돈 드는 실행마다 멈춤) 또는 **자동**(①, ②, ⑤, ⑥에서만 멈춤).

## 설치

1. 스킬 세트
   ```
   python3 install.py --workspace <작업폴더>     # 그 폴더에서만
   python3 install.py --user                     # 내 컴퓨터 전체
   ```
   Claude Code는 `.claude/skills/`, Codex는 `.agents/skills/`에서 스킬을 읽는다. 두 곳에 같은 스킬이 복사된다.
2. HyperFrames 스킬
   - Claude Code: 플러그인 `hyperframes@hyperframes` 설치
   - Codex: 작업 폴더에서 `npx skills add heygen-com/hyperframes`
3. 프로그램: Python 3.9 이상, FFmpeg, Node.js 22.19 이상. 선택: `pip install pillow`(콘티 시트), `pip install librosa`(박자 분석), `pip install fal-client`
4. 키: 작업 폴더의 `.env.example`을 `.env`로 복사하고 키를 넣는다. 키를 한 폴더에 모아 두었으면 `.env`에 `PROMO_SECRETS_DIR=<폴더>` 한 줄(그 안의 `*.env`를 모두 읽는다. `GOOGLE_API_KEY`는 `GEMINI_API_KEY`로 쓴다)
5. 음악: `install.py`가 Suno 연결(MCP)을 Claude Code와 Codex에 등록한다. 로그인은 처음 한 번 직접: Claude Code는 `/mcp` → suno → Authenticate, Codex는 `codex mcp login suno`. 등록하지 않으려면 `--no-suno`
6. 점검: 에이전트에게 "준비 점검 돌려 줘"

## 모델과 키

| 키 | 이미지 | 영상 | 기타 |
|---|---|---|---|
| `GEMINI_API_KEY` | Nano Banana 3 | Gemini Omni 1.2 Flash | Gemini 내레이션(TTS). 시청, 청취 검수는 사용자가 요청할 때만 |
| `OPENAI_API_KEY` | GPT Image 2.6 | | |
| `FAL_KEY` | | Seedance, Kling 4 | |
| `ELEVENLABS_API_KEY` (선택) | | | ElevenLabs 내레이션, 효과음 생성 |
| 없음 (Codex만) | `$imagegen` (구독 사용량) | | |
| Suno 로그인 | | | 음악 |
| 키 없음: 구독 계정 웹 | Gemini 앱, ChatGPT | Gemini 앱 | Suno 웹 |

## 폴더

```
07_영상제작 스킬세트/
  README.md
  install.py
  skills/                 스킬 8개 (설치할 때 복사되는 원본)
    promo-studio/
      SKILL.md, agents/openai.yaml
      references/00-setup ～ 07-edit.md (6단계는 06-narration, 06-music)
      scripts/            생성(gpt_image, nb3_image, omni_video, fal_video), 준비(check_setup, new_project),
                          검수(contact_sheet, clip_sheet, audio_check, 요청 시 gemini_review), 음악(beats), 편집(conform)
  workspace-template/     작업 폴더 견본 (AGENTS.md, CLAUDE.md, .env.example)
```

## 아직 확인하지 않은 것

- 생성 스크립트 4개(gpt_image, nb3_image, omni_video, fal_video)는 이전 판에서 실제 API로 시험했다. 이번 판에서는 키 읽는 방법과 프로젝트 폴더 찾는 방법만 바꿨다.
- `gemini_review.py`는 실제 제작 때 쓴 검수 스크립트를 일반화했다. 이번 판으로는 실제 호출을 하지 않았다.
- Suno MCP(`https://api.suno.com/mcp`) 등록은 Claude Code와 Codex 모두 확인했다("인증 필요" 상태까지). 로그인 뒤 실제 곡 생성은 시험하지 않았다.
- 비공식 Suno 중계 API(sunoapi.org 등)는 넣지 않았다. Suno 공식 경로가 아니고 상업 이용 근거를 남기기 어렵다.
