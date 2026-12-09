"""promo 스킬 세트를 Claude Code와 Codex가 읽는 위치에 설치한다.

작업 폴더에 설치 (그 폴더에서 Claude Code나 Codex를 열 때만 보인다):
  python3 install.py --workspace <작업폴더>
  -> <작업폴더>/.claude/skills/ 와 <작업폴더>/.agents/skills/ 에 스킬 복사
     작업 폴더 견본(AGENTS.md, CLAUDE.md, .env.example, projects/, brand/)은 없을 때만 복사

내 컴퓨터 전체에 설치 (어느 폴더에서든 보인다):
  python3 install.py --user
  -> ~/.claude/skills/ 와 ~/.agents/skills/

Suno 음악 연결(MCP)도 함께 등록한다. 이미 있으면 건드리지 않는다. 빼려면 --no-suno
  Claude Code: claude mcp add --transport http --scope user suno https://api.suno.com/mcp
  Codex:       codex mcp add suno --url https://api.suno.com/mcp (codex 명령이 없으면 ~/.codex/config.toml에 직접)
  로그인은 등록 뒤 사용자가 한 번 한다: Claude Code는 /mcp -> suno -> Authenticate, Codex는 codex mcp login suno

스킬 폴더는 덮어써서 최신으로 바꾼다. 작업 폴더의 문서와 .env는 덮어쓰지 않는다.
Windows에서 python3가 없으면 py install.py ...
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILLS = HERE / "skills"
TEMPLATE = HERE / "workspace-template"
SUNO_NAME = "suno"
SUNO_URL = "https://api.suno.com/mcp"


def run(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        return r.returncode, (r.stdout + r.stderr).strip()
    except Exception as e:  # 명령이 없거나 멈춤
        return 1, str(e)


def suno_claude():
    exe = shutil.which("claude")
    if not exe:
        print("  Claude Code: claude 명령이 없어 건너뜀. 설치 뒤 다시 실행하거나 직접:")
        print(f"    claude mcp add --transport http --scope user {SUNO_NAME} {SUNO_URL}")
        return
    code, _ = run([exe, "mcp", "get", SUNO_NAME])
    if code == 0:
        print("  Claude Code: suno가 이미 등록되어 있음")
        return
    code, out = run([exe, "mcp", "add", "--transport", "http", "--scope", "user", SUNO_NAME, SUNO_URL])
    if code == 0:
        print("  Claude Code: suno 등록. 로그인: Claude Code 안에서 /mcp -> suno -> Authenticate")
    else:
        print(f"  Claude Code: 등록 실패 ({out[-300:]})")


def suno_codex():
    codex_home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    cfg = codex_home / "config.toml"
    text = cfg.read_text(encoding="utf-8") if cfg.is_file() else ""
    if f"[mcp_servers.{SUNO_NAME}]" in text or "api.suno.com/mcp" in text:
        print("  Codex: suno가 이미 등록되어 있음")
        return
    exe = shutil.which("codex")
    if exe:
        code, out = run([exe, "mcp", "add", SUNO_NAME, "--url", SUNO_URL])
        if code == 0:
            print("  Codex: suno 등록. 로그인: 터미널에서 codex mcp login suno (플러그인 목록의 Suno로 로그인해도 된다)")
            return
        print(f"  Codex: codex mcp add 실패 ({out[-200:]}), 설정 파일에 직접 씁니다")
    codex_home.mkdir(parents=True, exist_ok=True)
    with open(cfg, "a", encoding="utf-8") as f:
        f.write(("\n" if text and not text.endswith("\n") else "") + f'\n[mcp_servers.{SUNO_NAME}]\nurl = "{SUNO_URL}"\n')
    print(f"  Codex: {cfg}에 suno 등록. 로그인: codex mcp login suno")


def copy_skills(dest_root):
    dest_root.mkdir(parents=True, exist_ok=True)
    names = []
    for s in sorted(SKILLS.iterdir()):
        if not (s / "SKILL.md").is_file():
            continue
        d = dest_root / s.name
        if d.exists():
            shutil.rmtree(d)
        shutil.copytree(s, d, ignore=shutil.ignore_patterns("__pycache__", ".DS_Store"))
        names.append(s.name)
    print(f"  {dest_root}: {', '.join(names)}")


def main():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except Exception:
            pass
    ap = argparse.ArgumentParser(description="promo 스킬 세트 설치")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--workspace", help="작업 폴더 경로")
    g.add_argument("--user", action="store_true", help="내 컴퓨터 전체 (~/.claude, ~/.agents)")
    ap.add_argument("--only", choices=["claude", "codex"], help="한쪽에만 설치")
    ap.add_argument("--no-suno", action="store_true", help="Suno 음악 연결(MCP)은 등록하지 않는다")
    args = ap.parse_args()

    root = Path.home() if args.user else Path(args.workspace).expanduser().resolve()
    print("스킬 설치:")
    if args.only != "codex":
        copy_skills(root / ".claude" / "skills")
    if args.only != "claude":
        copy_skills(root / ".agents" / "skills")

    if args.workspace:
        made = []
        for item in TEMPLATE.iterdir():
            if item.name == ".DS_Store":
                continue
            target = root / item.name
            if target.exists():
                continue
            if item.is_dir():
                shutil.copytree(item, target)
            else:
                shutil.copy2(item, target)
            made.append(item.name)
        if made:
            print("작업 폴더 견본: " + ", ".join(made))
        if not (root / ".env").exists():
            print("다음: .env.example을 복사해 .env로 이름을 바꾸고 키를 넣으세요.")

    if not args.no_suno:
        print("Suno 음악 연결 (내 계정 전체에 등록):")
        if args.only != "codex":
            suno_claude()
        if args.only != "claude":
            suno_codex()
        print("  로그인은 처음 한 번 직접 합니다. 음악 단계에서 로그인이 안 되어 있으면 에이전트가 방법을 알려 줍니다.")

    print("\n함께 필요한 것 (README 참고): HyperFrames 스킬, FFmpeg, Node.js 22.19 이상, Suno 유료 회원(상업 이용 시)")


if __name__ == "__main__":
    main()
