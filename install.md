# 설치 방법 (Codex에게 말로 시키기)

명령어를 몰라도 됩니다. Codex 채팅창에 아래 문장을 그대로 붙여 넣으세요. Codex가 명령 실행 승인을 물으면 "승인"을 누릅니다.

## 1. 처음 설치

```
https://github.com/jjh87fs/promo-studio-skills 를 내려받아서
python3 install.py --user 로 스킬을 설치하고,
npx skills add heygen-com/hyperframes 로 HyperFrames 스킬도 설치해 줘.
```

설치가 끝나면 다음이 준비됩니다.
- 홍보 영상 스킬 8개: Codex와 Claude Code 양쪽에 함께 설치됩니다.
- HyperFrames 스킬: 기획, 음악 배치, 편집의 기반입니다.
- Suno 음악 연결: 등록만 됩니다. 로그인은 아래 3번에서 직접 합니다.

설치가 끝나면 **Codex를 껐다 켭니다.** 그래야 새 스킬이 목록에 잡힙니다.

한 작업 폴더에서만 쓰려면 `--user` 대신 `--workspace <작업 폴더 경로>`라고 말합니다.

## 2. 키 넣기

AI 서비스 키는 채팅창에 붙여 넣지 않습니다. 작업 폴더의 `.env` 파일에 직접 넣습니다. Codex에게는 이렇게 말합니다.

```
작업 폴더에 .env.example을 복사해서 .env 파일을 만들어 줘. 키는 내가 직접 넣을게.
```

| 키 이름 | 쓰는 곳 | 꼭 필요한가 |
|---|---|---|
| `GEMINI_API_KEY` | Nano Banana 3 이미지, Gemini Omni 영상, 내레이션, 검수 | 추천 |
| `OPENAI_API_KEY` | GPT Image 이미지 | 선택 |
| `FAL_KEY` | Seedance, Kling 영상 | 선택 |
| `ELEVENLABS_API_KEY` | ElevenLabs 내레이션, 효과음 생성 | 선택 |

키를 한 폴더에 모아 두었으면 `.env`에 `PROMO_SECRETS_DIR=<키 폴더 경로>` 한 줄만 넣어도 됩니다.

키가 없어도 됩니다. Gemini, ChatGPT, Suno 구독 계정이 있으면 웹에서 만들 수 있습니다. 영상을 만들 때 에이전트가 "API 키 / 웹 자동 / 웹 직접" 중에서 고르게 합니다. 웹 자동을 고르면 에이전트가 브라우저를 조작합니다. 그 사이트에는 미리 직접 로그인해 둡니다. Claude Code는 Chrome 확장(Claude in Chrome)이 연결되어 있어야 합니다.

## 3. Suno 로그인 (음악을 쓸 때, 처음 한 번)

로그인 창은 저절로 뜨지 않습니다. 터미널에서 직접 실행합니다.

```
codex mcp login suno
```

브라우저가 열리면 Suno 계정으로 로그인하고 승인합니다. Codex 플러그인 목록에서 Suno를 골라 로그인해도 됩니다. 광고에 쓸 음악은 Suno 유료 회원(Pro, Premier)으로 만들어야 합니다.

## 4. 준비 점검

```
promo-studio 준비 점검 돌려 줘.
```

빠진 프로그램(FFmpeg, Node.js 등)이나 키가 있으면 알려 줍니다.

## 5. 영상 만들기 시작

```
$promo-studio 이 제품 사진과 로고로 홍보 영상 만들어 줘. 컨셉은 "..."
```

사진과 로고 파일은 채팅창에 끌어다 놓거나 파일 경로를 적습니다. 그다음은 에이전트가 하나씩 물어보며 진행합니다.

## 6. 새 버전으로 업데이트

```
promo-studio-skills 폴더에서 git pull 하고 python3 install.py --user 다시 실행해 줘.
```

업데이트가 끝나면 Codex를 껐다 켭니다.

## Claude Code에서 쓸 때

설치 문장은 1번과 같습니다. 다른 점은 세 가지입니다.
- HyperFrames: Claude Code에서는 `/plugin`에서 `hyperframes@hyperframes`를 설치해도 됩니다.
- Suno 로그인: Claude Code 안에서 `/mcp`를 입력하고 suno를 고른 뒤 Authenticate를 누릅니다.
- 시작: `$promo-studio` 대신 `/promo-studio`로 시작합니다.
