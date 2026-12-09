"""promo-studio 스킬 세트의 스크립트가 함께 쓰는 도구 (파이썬 기본 기능만 사용)."""
import base64
import json
import mimetypes
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path


def setup_console():
    """한글 출력이 깨져도 멈추지 않게 한다."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except Exception:
            pass


def die(msg, code=1):
    print("오류: " + msg, file=sys.stderr)
    sys.exit(code)


def find_env_file(start=None):
    """현재 폴더부터 위로 올라가며 .env 파일을 찾는다."""
    here = Path(start or os.getcwd()).resolve()
    for folder in [here, *here.parents]:
        candidate = folder / ".env"
        if candidate.is_file():
            return candidate
    return None


def _read_env_lines(path):
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


# 같은 키를 다른 이름으로 저장해 둔 경우를 받아 준다. (왼쪽 이름이 없을 때 오른쪽 값을 쓴다)
KEY_ALIASES = {"GEMINI_API_KEY": ["GOOGLE_API_KEY"], "FAL_KEY": ["FAL_API_KEY"]}


def load_env():
    """키를 읽는다. 이미 있는 환경 변수는 덮어쓰지 않는다. 키 값은 출력하지 않는다.

    찾는 순서:
    1. 이미 설정된 환경 변수
    2. 현재 폴더부터 위로 올라가며 처음 만나는 .env
    3. PROMO_SECRETS_DIR (환경 변수나 .env에 적은 폴더) 안의 모든 *.env 파일
    """
    env_file = find_env_file()
    if env_file:
        _read_env_lines(env_file)
    secrets = os.environ.get("PROMO_SECRETS_DIR", "").strip()
    if secrets and Path(secrets).expanduser().is_dir():
        for f in sorted(Path(secrets).expanduser().glob("*.env")):
            try:
                _read_env_lines(f)
            except Exception:
                continue
    for name, others in KEY_ALIASES.items():
        if not os.environ.get(name, "").strip():
            for o in others:
                if os.environ.get(o, "").strip():
                    os.environ[name] = os.environ[o].strip()
                    break
    return env_file


def require_key(name):
    value = os.environ.get(name, "").strip()
    if not value:
        die(f"{name} 키가 없습니다. 작업 폴더의 .env 파일에 {name}=키 형식으로 한 줄 넣어 주세요.")
    return value


def http_json(method, url, headers=None, body=None, timeout=300):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    all_headers = {"Content-Type": "application/json"} if data is not None else {}
    all_headers.update(headers or {})
    req = urllib.request.Request(url, data=data, headers=all_headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:3000]
        die(f"서버가 요청을 거절했습니다 (HTTP {e.code}).\n{detail}")
    except urllib.error.URLError as e:
        die(
            f"인터넷 연결에 실패했습니다: {e.reason}\n"
            "Claude Code나 Codex가 네트워크 사용 승인을 물으면 승인해 주세요."
        )
    except TimeoutError:
        die("서버 응답이 너무 늦어 중단했습니다. 잠시 뒤 다시 시도해 주세요.")
    if not raw:
        return {}
    return json.loads(raw.decode("utf-8"))


def download(url, out_path):
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with urllib.request.urlopen(url, timeout=600) as resp, open(out_path, "wb") as f:
            while True:
                chunk = resp.read(1 << 20)
                if not chunk:
                    break
                f.write(chunk)
    except urllib.error.URLError as e:
        die(f"결과 파일을 내려받지 못했습니다: {e}")
    return out_path


def mime_of(path):
    mime, _ = mimetypes.guess_type(str(path))
    if mime and mime.startswith("image/"):
        return mime
    suffix = Path(path).suffix.lower()
    return {".heic": "image/heic", ".heif": "image/heif", ".webp": "image/webp"}.get(suffix, "image/jpeg")


def b64_file(path):
    return base64.b64encode(Path(path).read_bytes()).decode("ascii")


def save_json(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def read_prompt(args):
    if getattr(args, "prompt_file", None):
        return Path(args.prompt_file).read_text(encoding="utf-8-sig").strip()
    if getattr(args, "prompt", None):
        return args.prompt.strip()
    return ""


def check_images(paths, max_count=None, label="이미지"):
    paths = [Path(p) for p in paths or []]
    for p in paths:
        if not p.is_file():
            die(f"{label} 파일을 찾을 수 없습니다: {p}")
    if max_count is not None and len(paths) > max_count:
        die(f"{label}는 최대 {max_count}장까지 넣을 수 있습니다. 지금 {len(paths)}장입니다.")
    return paths


# ---------------------------------------------------------------------------
# 예산과 지출 기록
# <프로젝트>/project.json  설정과 진행 상태. 이 파일이 있는 폴더가 프로젝트 폴더다
# <프로젝트>/budget.json   {"limit_usd": 15}   사용자가 승인한 한도
# <프로젝트>/spend.jsonl   돈이 드는 실행마다 한 줄씩 자동 기록
# ---------------------------------------------------------------------------

def project_dir_of(out_path):
    """결과 파일 경로에서 프로젝트 폴더(project.json 또는 budget.json이 있는 폴더)를 찾는다.
    없으면 예전 방식(projects/<영상>)으로 찾고, 그래도 없으면 None."""
    p = Path(out_path).resolve()
    for folder in [p.parent, *p.parents]:
        if (folder / "project.json").is_file() or (folder / "budget.json").is_file():
            return folder
    for folder in [p.parent, *p.parents]:
        if folder.parent.name == "projects":
            return folder
    return None


def spent_usd(project):
    f = Path(project) / "spend.jsonl"
    if not f.is_file():
        return 0.0
    total = 0.0
    for line in f.read_text(encoding="utf-8").splitlines():
        try:
            total += float(json.loads(line).get("usd", 0))
        except Exception:
            continue
    return total


def enforce_budget(out_path, cost):
    """--yes로 실제 실행하기 직전에 부른다. budget.json 한도를 넘으면 실행을 막는다."""
    project = project_dir_of(out_path)
    if not project:
        return
    spent = spent_usd(project)
    bfile = project / "budget.json"
    if not bfile.is_file():
        print(f"이 영상에 지금까지 쓴 돈: 약 {spent:.2f}달러 (예산 한도 없음)")
        return
    try:
        limit = float(json.loads(bfile.read_text(encoding="utf-8")).get("limit_usd", 0))
    except Exception:
        die(f'{bfile} 형식이 잘못됐습니다. 예: {{"limit_usd": 15}}')
    left = limit - spent
    print(f"예산: 한도 {limit:.2f}달러, 쓴 돈 {spent:.3f}달러, 남은 돈 {left:.3f}달러")
    if spent + cost > limit:
        die(
            f"이번 실행(약 {cost:.3f}달러)이 남은 예산({left:.3f}달러)을 넘어서 실행하지 않았습니다.\n"
            "사용자에게 예산을 늘릴지, 해상도나 길이를 줄일지 물어보세요. "
            "늘리기로 하면 budget.json의 limit_usd를 고칩니다."
        )


def record_spend(out_path, tool, model, usd, note=""):
    project = project_dir_of(out_path)
    if not project:
        return
    from datetime import datetime

    line = {
        "time": datetime.now().isoformat(timespec="seconds"),
        "tool": tool,
        "model": model,
        "usd": round(float(usd), 4),
        "out": str(Path(out_path)),
        "note": note,
    }
    project.mkdir(parents=True, exist_ok=True)
    with open(project / "spend.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(line, ensure_ascii=False) + "\n")
