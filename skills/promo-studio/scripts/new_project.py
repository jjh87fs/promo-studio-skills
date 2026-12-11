"""새 영상 프로젝트 폴더를 만든다. 돈이 들지 않는다.

예시:
  python new_project.py --root projects --name 머그_겨울광고 --asset ~/Downloads/머그.png --asset ~/Downloads/로고.png
  -> projects/261209_머그_겨울광고/ 아래에 폴더, project.json, budget.json(한도 0) 생성, 소재 복사

이미 있으면 덮어쓰지 않고 빠진 폴더만 만든다.
"""
import argparse
import json
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common as c  # noqa: E402

FOLDERS = [
    "01_소재",
    "02_기획",
    "03_키프레임/blocks", "03_키프레임/prompts", "03_키프레임/_원본", "03_키프레임/_폐기",
    "04_영상클립/prompts", "04_영상클립/sheets", "04_영상클립/_폐기",
    "05_음악",
    "06_편집",
    "07_완성",
]

PROJECT_TEMPLATE = {
    "name": "",
    "created": "",
    "basics": {
        "purpose": None,        # 홍보 목적과 보는 사람이 할 행동
        "channel": None,        # 인스타 릴스, 유튜브, 상세페이지, 매장 화면...
        "aspect": None,         # 16:9, 9:16, 1:1, 4:5
        "length_s": None,       # 15, 30, 45, 60
        "resolution": None,     # 1080p
        "fps": None,            # 24 (필름 느낌), 30 (일반)
        "concept": None,        # 사용자가 준 컨셉 한 줄
        "style": None,          # 영상미 (예: 아트필름, 밝은 광고, 다큐)
        "characters": None,     # 캐릭터나 인물
        "text_on_screen": None, # 자막과 문구, 언어
        "ending": None,         # 마지막 화면 (로고, 문구, 연락처)
        "music": None,          # 음악 분위기, 보컬 여부
        "sound": None,          # 내레이션(넣을지, 엔진, 목소리, 말투), 효과음
        "must_have": None,
        "must_not": None,
    },
    "filled_by": {},            # 항목별 "user"(사용자가 줌) 또는 "model"(알아서: 모델이 정함)
    "story_mode": None,         # "F" 완전히 맡기기 / "A" 스토리 3안 제안 / "B" 사용자 스토리 → 발전안
    "models": {"image": None, "video": None, "music": None},
    "routes": {"image": None, "video": None, "music": None},  # "api:<모델>" / "codex:imagegen" / "web-auto:<사이트>" / "web-manual:<사이트>" / "mcp:suno"
    "progress_mode": None,      # "단계별" 또는 "자동"
    "gates": {},                # 검토 지점마다 결정과 날짜
}


def main():
    c.setup_console()
    ap = argparse.ArgumentParser(description="새 영상 프로젝트")
    ap.add_argument("--root", default="projects", help="프로젝트를 만들 상위 폴더 (기본: projects)")
    ap.add_argument("--name", required=True, help="영상 이름 (예: 머그_겨울광고)")
    ap.add_argument("--no-date", action="store_true", help="이름 앞에 날짜(YYMMDD_)를 붙이지 않는다")
    ap.add_argument("--asset", action="append", default=[], help="제품 사진, 로고 등 소재 파일 (여러 번)")
    args = ap.parse_args()

    name = args.name if args.no_date else f"{datetime.now():%y%m%d}_{args.name}"
    proj = Path(args.root).expanduser() / name
    for f in FOLDERS:
        (proj / f).mkdir(parents=True, exist_ok=True)
    pj = proj / "project.json"
    if not pj.is_file():
        data = dict(PROJECT_TEMPLATE)
        data["name"] = args.name
        data["created"] = datetime.now().isoformat(timespec="seconds")
        pj.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    bj = proj / "budget.json"
    if not bj.is_file():
        bj.write_text(json.dumps({"limit_usd": 0}, indent=2), encoding="utf-8")
    copied = []
    for a in args.asset:
        src = Path(a).expanduser()
        if not src.is_file():
            print(f"건너뜀 (파일 없음): {src}")
            continue
        dst = proj / "01_소재" / src.name
        if not dst.exists():
            shutil.copy2(src, dst)
        copied.append(dst.name)
    print(f"프로젝트 폴더: {proj.resolve()}")
    if copied:
        print("복사한 소재: " + ", ".join(copied))
    print("예산 한도는 0달러로 시작합니다. 사용자가 승인한 금액을 budget.json에 넣기 전에는 생성 스크립트가 실행되지 않습니다.")


if __name__ == "__main__":
    main()
