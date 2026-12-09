"""promo 스킬 세트를 Claude Code와 Codex가 읽는 위치에 설치한다.

작업 폴더에 설치 (그 폴더에서 Claude Code나 Codex를 열 때만 보인다):
  python3 install.py --workspace <작업폴더>
  -> <작업폴더>/.claude/skills/ 와 <작업폴더>/.agents/skills/ 에 스킬 복사
     작업 폴더 견본(AGENTS.md, CLAUDE.md, .env.example, projects/, brand/)은 없을 때만 복사

내 컴퓨터 전체에 설치 (어느 폴더에서든 보인다):
  python3 install.py --user
  -> ~/.claude/skills/ 와 ~/.agents/skills/

스킬 폴더는 덮어써서 최신으로 바꾼다. 작업 폴더의 문서와 .env는 덮어쓰지 않는다.
Windows에서 python3가 없으면 py install.py ...
"""
import argparse
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILLS = HERE / "skills"
TEMPLATE = HERE / "workspace-template"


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

    print("\n함께 필요한 것 (README 참고): HyperFrames 스킬, FFmpeg, Node.js 22.19 이상, Suno 연결(음악)")


if __name__ == "__main__":
    main()
