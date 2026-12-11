"""작업 준비 상태를 점검한다. 돈이 들지 않는다. 키 내용은 출력하지 않는다."""
import os
import shutil
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common as c  # noqa: E402


def reachable(url, headers=None):
    req = urllib.request.Request(url, headers=headers or {}, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return True, r.status
    except urllib.error.HTTPError as e:
        return True, e.code  # 서버까지는 닿았다
    except Exception as e:  # noqa: BLE001
        return False, str(e)


def main():
    c.setup_console()
    ok_all = True

    def line(ok, label, note=""):
        nonlocal ok_all
        ok_all = ok_all and ok
        print(("[통과] " if ok else "[확인 필요] ") + label + (f": {note}" if note else ""))

    v = sys.version_info
    line(v >= (3, 9), "파이썬 버전", f"{v.major}.{v.minor}")

    env_file = c.load_env()
    line(env_file is not None or bool(os.environ.get("PROMO_SECRETS_DIR")), ".env 파일", str(env_file) if env_file else "작업 폴더에 .env가 없습니다 (환경 변수로 키를 줬다면 무시)")
    has = {n: bool(os.environ.get(n, "").strip()) for n in ("GEMINI_API_KEY", "FAL_KEY", "OPENAI_API_KEY", "ELEVENLABS_API_KEY")}
    for name, ok in has.items():
        print(f"[{'있음' if ok else '없음'}] {name}")
    line(has["GEMINI_API_KEY"] or has["FAL_KEY"], "영상용 키", "GEMINI_API_KEY 또는 FAL_KEY 중 하나는 필요합니다" if not (has["GEMINI_API_KEY"] or has["FAL_KEY"]) else "")

    try:
        import fal_client  # noqa: F401

        line(True, "fal-client 패키지", "설치됨")
    except ImportError:
        print("[선택] fal-client 패키지: 없음. 'pip install fal-client'로 설치하면 이미지 업로드가 안정적입니다.")

    ff = shutil.which("ffmpeg")
    if ff:
        line(True, "FFmpeg", ff)
    else:
        print("[선택] FFmpeg: 없음. 검수용 장면 추출과 최종 이어 붙이기에 필요합니다.")

    node = shutil.which("node")
    if node:
        try:
            import subprocess

            ver = subprocess.run([node, "-v"], capture_output=True, text=True, timeout=10).stdout.strip()
            parts = [int(x) for x in ver.lstrip("v").split(".")[:2]]
            good = parts[0] > 22 or (parts[0] == 22 and parts[1] >= 19)
            print(("[통과]" if good else "[선택]") + f" Node.js {ver}" + ("" if good else ": HyperFrames 편집에는 22.19 이상이 필요합니다."))
        except Exception:
            print("[선택] Node.js: 버전을 읽지 못했습니다. 'node -v'로 확인하세요.")
    else:
        print("[선택] Node.js: 없음. HyperFrames 편집(음악 박자 맞춤)에 필요합니다. 없으면 FFmpeg로 편집합니다.")

    ok, note = reachable("https://queue.fal.run/")
    line(ok, "fal.ai 연결", f"응답 {note}" if ok else f"실패 ({note}). 에이전트(Claude Code, Codex)의 네트워크 사용 승인을 확인하세요.")

    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if key:
        ok, status = reachable(
            "https://generativelanguage.googleapis.com/v1beta/models?pageSize=1",
            headers={"x-goog-api-key": key},
        )
        if not ok:
            line(False, "Gemini 연결", f"실패 ({status}). 에이전트(Claude Code, Codex)의 네트워크 사용 승인을 확인하세요.")
        else:
            line(status == 200, "Gemini 키 확인", "정상" if status == 200 else f"응답 {status}. 400이면 키가 틀린 것입니다(잘린 복사, PC 환경 변수의 예전 키).")

    okey = os.environ.get("OPENAI_API_KEY", "").strip()
    if okey:
        ok, status = reachable("https://api.openai.com/v1/models", headers={"Authorization": f"Bearer {okey}"})
        if not ok:
            line(False, "OpenAI 연결", f"실패 ({status}). 에이전트(Claude Code, Codex)의 네트워크 사용 승인을 확인하세요.")
        else:
            line(status == 200, "OpenAI 키 확인", "정상" if status == 200 else f"응답 {status}. 키를 다시 확인하세요.")

    # 함께 쓰는 스킬이 깔려 있는지 본다 (작업 폴더와 사용자 폴더, Claude와 Codex 위치 모두)
    roots = []
    if env_file:
        roots += [env_file.parent / ".claude" / "skills", env_file.parent / ".agents" / "skills"]
    here = Path(__file__).resolve().parents[2]  # 이 스킬 세트가 깔린 skills 폴더
    roots += [here, Path.home() / ".claude" / "skills", Path.home() / ".agents" / "skills", Path.home() / ".codex" / "skills"]
    plugin_hf = any((Path.home() / ".claude" / "plugins").glob("**/hyperframes-creative/SKILL.md")) if (Path.home() / ".claude" / "plugins").is_dir() else False

    def has_skill(name):
        return any((r / name / "SKILL.md").is_file() for r in roots)

    for name in ["promo-image-gpt", "promo-image-nanobanana", "promo-video-omni", "promo-video-seedance", "promo-video-kling", "promo-music-suno", "promo-web-subscription"]:
        print(("[통과]" if has_skill(name) else "[확인 필요]") + f" {name} 스킬" + ("" if has_skill(name) else ": 없음. 스킬 세트를 install.py로 다시 설치하세요."))
    hf = has_skill("hyperframes-creative") or plugin_hf
    print(("[통과]" if hf else "[확인 필요]") + " HyperFrames 스킬(hyperframes-creative 포함): " + ("설치됨" if hf else "없음. 기획과 편집에 필요합니다. README의 설치 방법을 따르세요."))

    print("\n쓸 수 있는 모델:")
    print("  이미지: " + ", ".join(
        (["Nano Banana 3"] if has["GEMINI_API_KEY"] else [])
        + (["GPT Image (API)"] if has["OPENAI_API_KEY"] else [])
        + ["Codex 내장 이미지 생성 (Codex에서만, ChatGPT 유료 구독 사용량)"]))
    vids = (["Gemini Omni 1.2 Flash"] if has["GEMINI_API_KEY"] else []) + (
        ["Kling 4", "Seedance 2.5 Flash / 2.0 mini"] if has["FAL_KEY"] else [])
    print("  영상: " + (", ".join(vids) if vids else "없음 (키를 넣어 주세요)"))
    print("  (키가 있어도 결제나 크레딧이 없으면 생성 때 거절됩니다)")

    print("\n모두 통과했습니다." if ok_all else "\n'확인 필요' 항목을 먼저 해결하세요.")


if __name__ == "__main__":
    main()
