"""Safe Boot-Only & On-Demand GitHub Auto-Updater (standard library only).

Design principles ("do not break anything"):
- Checks automatically ONLY during Windows startup (--on-boot) after network settles,
  with zero continuous periodic polling while the user works or games.
- Reads lightweight `version.json` + commit `ETag` (`304 Not Modified` does not consume GitHub API quota).
- Downloads to isolated `data/_update_stage/`, validates Zip-Slip safety and required entrypoints,
  and runs `python -m compileall -q` BEFORE touching any live file.
- NEVER overwrites or deletes `data/`, `python/`, `*.lnk`, or `PCBoost.exe`.
- Backs up current code to `data/_update_prev/` and triggers automatic rollback if the updated build
  crashes before completing startup (`mark_boot_ok()`).
"""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

from . import __version__, settings, util

VERSION_FILE = util.APP_DIR / "version.json"
STATE_FILE = util.DATA_DIR / "update_state.json"
STAGE_DIR = util.DATA_DIR / "_update_stage"
PREV_DIR = util.DATA_DIR / "_update_prev"
PENDING_FILE = util.DATA_DIR / "_update_pending.json"
BOOT_OK_FILE = util.DATA_DIR / ".boot_ok"

MANAGED_FILES = (
    "main.py",
    "Start_PC_Boost.bat",
    "PCBoost_Guide.html",
    "README.md",
    "version.json",
    ".gitignore",
)
MANAGED_DIRS = ("pcboost", "assets")
REQUIRED_FILES = (
    "main.py",
    "pcboost/__init__.py",
    "pcboost/webui/server.py",
    "pcboost/webui/static/index.html",
)
MAX_ZIP_BYTES = 150 * 1024 * 1024  # 150 MB safety cap (includes bundled portable python/)

_UPDATE_LOCK = threading.Lock()
_BOOT_WORKER_STARTED = False


def _now_str() -> str:
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _parse_ver(v: str) -> tuple[int, ...]:
    nums: list[int] = []
    for part in str(v or "").strip().lstrip("vV").split("."):
        digits = "".join(ch for ch in part if ch.isdigit())
        nums.append(int(digits) if digits else 0)
    return tuple(nums)


def local_manifest() -> dict:
    data = {"version": __version__, "build": 1, "branch": settings.DEFAULT_GITHUB_BRANCH, "notes": ""}
    try:
        raw = json.loads(VERSION_FILE.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            data.update(raw)
    except (OSError, ValueError):
        pass
    data["version"] = str(data.get("version") or __version__)
    try:
        data["build"] = int(data.get("build") or 1)
    except (TypeError, ValueError):
        data["build"] = 1
    data["branch"] = str(data.get("branch") or settings.DEFAULT_GITHUB_BRANCH).strip() or "main"
    return data


def load_state() -> dict:
    try:
        raw = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            return raw
    except (OSError, ValueError):
        pass
    return {}


def _save_state(updates: dict) -> dict:
    cur = load_state()
    cur.update(updates)
    tmp = STATE_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(cur, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, STATE_FILE)
    return cur


def is_configured(repo: str | None = None) -> bool:
    r = settings.effective_github_repo(repo)
    return bool(r and "/" in r)


def status_summary() -> dict:
    loc = local_manifest()
    st = load_state()
    repo = settings.effective_github_repo()
    return {
        "configured": bool(repo),
        "repo": repo,
        "branch": loc["branch"],
        "version": loc["version"],
        "build": loc["build"],
        "local_sha": str(st.get("local_sha") or "")[:7],
        "last_checked": st.get("last_checked") or "",
        "last_updated": st.get("last_updated") or "",
        "last_status": st.get("last_status") or "",
        "last_error": st.get("last_error") or "",
        "frozen": bool(getattr(sys, "frozen", False)),
    }


def _http_get_json(url: str, headers: dict[str, str] | None = None, timeout: int = 15) -> tuple[int, dict, dict | None]:
    hdrs = {"User-Agent": f"PCBoost/{__version__}"}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, headers=hdrs)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            resp_hdrs = {k.lower(): v for k, v in resp.headers.items()}
            return resp.status, resp_hdrs, json.loads(body)
    except urllib.error.HTTPError as e:
        if e.code == 304:
            return 304, {k.lower(): v for k, v in e.headers.items()}, None
        raise


def check_update(repo: str | None = None, branch: str | None = None, manual: bool = False) -> dict:
    """Check GitHub `version.json` + commit SHA (with ETag). Never throws on unconfigured repo."""
    repo_norm = settings.effective_github_repo(repo)
    loc = local_manifest()
    br = (branch or loc["branch"] or "main").strip()
    if not repo_norm:
        return {
            "configured": False,
            "has_update": False,
            "current_version": loc["version"],
            "current_build": loc["build"],
            "reason": "لم يتم تحديد مستودع GitHub بعد.",
        }

    st = load_state()
    local_sha = str(st.get("local_sha") or "")
    saved_etag = str(st.get("etag") or "")

    # 1) Fetch lightweight version.json from raw.githubusercontent.com
    raw_url = f"https://raw.githubusercontent.com/{repo_norm}/{br}/version.json"
    if manual:
        raw_url += f"?t={int(time.time())}"

    remote_ver = loc["version"]
    remote_build = loc["build"]
    remote_notes = ""
    raw_ok = False
    try:
        _, _, rdata = _http_get_json(raw_url, headers={"Cache-Control": "no-cache"}, timeout=15)
        if isinstance(rdata, dict):
            remote_ver = str(rdata.get("version") or loc["version"])
            remote_build = int(rdata.get("build") or 0)
            remote_notes = str(rdata.get("notes") or "")[:400]
            raw_ok = True
    except urllib.error.HTTPError as e:
        if e.code != 404:
            _save_state({"last_checked": _now_str(), "last_status": "error", "last_error": f"HTTP {e.code}"})
            raise RuntimeError(f"تعذر قراءة ملف التحديث من GitHub ({e.code}).") from e
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
        _save_state({"last_checked": _now_str(), "last_status": "offline", "last_error": str(e)})
        raise

    # 2) Also check commit SHA via ETag (304 Not Modified does NOT count against GitHub REST limit)
    remote_sha = local_sha
    new_etag = saved_etag
    commit_url = f"https://api.github.com/repos/{repo_norm}/commits/{br}"
    try:
        hdrs = {"Accept": "application/vnd.github+json"}
        if saved_etag and not manual:
            hdrs["If-None-Match"] = saved_etag
        code, rhdrs, cdata = _http_get_json(commit_url, headers=hdrs, timeout=15)
        if code == 200 and isinstance(cdata, dict):
            remote_sha = str(cdata.get("sha") or "")
            new_etag = rhdrs.get("etag") or saved_etag
            if not remote_notes:
                remote_notes = str(((cdata.get("commit") or {}).get("message") or ""))[:300]
    except urllib.error.HTTPError as e:
        if not raw_ok and e.code == 404:
            raise RuntimeError(f"لم يتم العثور على المستودع أو الفرع ({repo_norm}/{br}).") from e
        # If API rate-limited (403) but raw version.json succeeded, continue smoothly using version.json
        if not raw_ok:
            raise RuntimeError(f"خطأ من GitHub API ({e.code}).") from e
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        if not raw_ok:
            raise

    ver_newer = _parse_ver(remote_ver) > _parse_ver(loc["version"])
    build_newer = remote_build > loc["build"]

    # On first ever check from a fresh download, record initial baseline SHA without triggering self-redownload
    # unless version/build in remote version.json is already newer than local.
    if not local_sha and remote_sha and not (ver_newer or build_newer):
        local_sha = remote_sha

    sha_changed = bool(local_sha and remote_sha and remote_sha != local_sha)
    has_update = ver_newer or build_newer or sha_changed

    _save_state({
        "local_version": loc["version"],
        "local_build": loc["build"],
        "local_sha": local_sha,
        "etag": new_etag,
        "last_checked": _now_str(),
        "last_status": "update_available" if has_update else "up_to_date",
        "last_error": "",
    })

    return {
        "configured": True,
        "repo": repo_norm,
        "branch": br,
        "has_update": has_update,
        "current_version": loc["version"],
        "current_build": loc["build"],
        "latest_version": remote_ver,
        "latest_build": remote_build,
        "latest_sha": remote_sha,
        "etag": new_etag,
        "notes": remote_notes,
    }


def _find_python_exe(windowless: bool = True) -> str:
    if not getattr(sys, "frozen", False):
        cur = Path(sys.executable)
        if windowless:
            pyw = cur.with_name("pythonw.exe")
            if pyw.is_file():
                return str(pyw)
        else:
            py = cur.with_name("python.exe")
            if py.is_file():
                return str(py)
        return str(cur)
    cand = util.APP_DIR / "python" / ("pythonw.exe" if windowless else "python.exe")
    if cand.is_file():
        return str(cand)
    return sys.executable


def _safe_extract_zip(zip_path: Path, dest_dir: Path) -> Path:
    base = dest_dir.resolve()
    with zipfile.ZipFile(zip_path, "r") as zf:
        for member in zf.infolist():
            target = (base / member.filename).resolve()
            if target != base and base not in target.parents:
                raise RuntimeError(f"مسار غير آمن داخل الأرشيف: {member.filename}")
        zf.extractall(base)

    children = [p for p in base.iterdir() if p.is_dir()]
    if len(children) == 1 and (children[0] / "main.py").is_file():
        return children[0]
    if (base / "main.py").is_file():
        return base
    raise RuntimeError("الأرشيف لا يحتوي على بنية PC Boost الصحيحة (main.py مفقود).")


def _validate_stage(stage_root: Path) -> None:
    for rel in REQUIRED_FILES:
        if not (stage_root / rel).is_file():
            raise RuntimeError(f"ملف أساسي مفقود في التحديث: {rel}")

    py_files = [stage_root / "main.py", *(stage_root / "pcboost").rglob("*.py")]
    for py_file in py_files:
        try:
            src = py_file.read_text(encoding="utf-8-sig")
            compile(src, str(py_file), "exec")
        except (OSError, UnicodeDecodeError, SyntaxError, ValueError) as exc:
            rel = py_file.relative_to(stage_root)
            raise RuntimeError(f"فشل فحص سلامة كود بايثون ({rel}): {exc}") from exc


def _backup_live_to_prev() -> None:
    if PREV_DIR.exists():
        shutil.rmtree(PREV_DIR, ignore_errors=True)
    PREV_DIR.mkdir(parents=True, exist_ok=True)
    for fname in MANAGED_FILES:
        src = util.APP_DIR / fname
        if src.is_file():
            shutil.copy2(src, PREV_DIR / fname)
    for dname in MANAGED_DIRS:
        src_d = util.APP_DIR / dname
        if src_d.is_dir():
            shutil.copytree(
                src_d,
                PREV_DIR / dname,
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo"),
                dirs_exist_ok=True,
            )


def stage_and_validate(info: dict) -> Path:
    """Download GitHub zipball into data/_update_stage and verify syntax before applying."""
    repo = info["repo"]
    branch = info["branch"]
    zip_url = f"https://github.com/{repo}/archive/refs/heads/{branch}.zip"

    if STAGE_DIR.exists():
        shutil.rmtree(STAGE_DIR, ignore_errors=True)
    STAGE_DIR.mkdir(parents=True, exist_ok=True)
    zip_path = STAGE_DIR / "update.zip"
    extract_dir = STAGE_DIR / "extracted"
    extract_dir.mkdir(parents=True, exist_ok=True)

    req = urllib.request.Request(zip_url, headers={"User-Agent": f"PCBoost/{__version__}"})
    total = 0
    with urllib.request.urlopen(req, timeout=180) as resp, open(zip_path, "wb") as out:
        while True:
            chunk = resp.read(65536)
            if not chunk:
                break
            total += len(chunk)
            if total > MAX_ZIP_BYTES:
                raise RuntimeError("حجم التحديث يتجاوز الحد الأقصى المسموح.")
            out.write(chunk)

    stage_root = _safe_extract_zip(zip_path, extract_dir)
    _validate_stage(stage_root)
    util.info(f"تم تحميل وفحص التحديث بنجاح ({info.get('latest_version')} build {info.get('latest_build')}).")
    return stage_root


_APPLY_SCRIPT = r'''"""Standalone atomic updater helper (stdlib only)."""
import ctypes
import datetime
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

MANAGED_FILES = ("main.py", "Start_PC_Boost.bat", "PCBoost_Guide.html", "README.md", "version.json", ".gitignore")
MANAGED_DIRS = ("pcboost", "assets")

def wait_pid_exit(pid: int, timeout: float = 18.0) -> None:
    if pid <= 0:
        return
    try:
        k32 = ctypes.windll.kernel32
        h = k32.OpenProcess(0x00100000 | 0x1000, False, pid)
        if h:
            k32.WaitForSingleObject(h, int(timeout * 1000))
            k32.CloseHandle(h)
            return
    except Exception:
        pass
    time.sleep(2.0)

def sync_dir(src_root: Path, dst_root: Path) -> None:
    src_files = set()
    for root, dirs, files in os.walk(src_root):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        rel_dir = Path(root).relative_to(src_root)
        (dst_root / rel_dir).mkdir(parents=True, exist_ok=True)
        for fn in files:
            if fn.endswith((".pyc", ".pyo")):
                continue
            rel = rel_dir / fn
            src_files.add(rel)
            shutil.copy2(Path(root) / fn, dst_root / rel)

    # Remove obsolete managed files inside pcboost/assets only (never touches data/ or python/)
    for root, dirs, files in os.walk(dst_root, topdown=False):
        if Path(root).name == "__pycache__":
            shutil.rmtree(root, ignore_errors=True)
            continue
        rel_dir = Path(root).relative_to(dst_root)
        for fn in files:
            rel = rel_dir / fn
            if rel not in src_files:
                try:
                    (dst_root / rel).unlink()
                except OSError:
                    pass

def main() -> None:
    cfg = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    app_dir = Path(cfg["app_dir"])
    stage_root = Path(cfg["stage_root"])
    log_path = app_dir / "data" / "logs" / "update_apply.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        wait_pid_exit(int(cfg["old_pid"]))
        time.sleep(0.4)
        for fn in MANAGED_FILES:
            sp = stage_root / fn
            if sp.is_file():
                shutil.copy2(sp, app_dir / fn)
        for dn in MANAGED_DIRS:
            sd = stage_root / dn
            if sd.is_dir():
                sync_dir(sd, app_dir / dn)

        state_file = app_dir / "data" / "update_state.json"
        st = {}
        try:
            st = json.loads(state_file.read_text(encoding="utf-8"))
        except Exception:
            pass
        st.update({
            "local_version": cfg.get("latest_version", st.get("local_version", "")),
            "local_build": cfg.get("latest_build", st.get("local_build", 1)),
            "local_sha": cfg.get("latest_sha", st.get("local_sha", "")),
            "etag": cfg.get("etag", st.get("etag", "")),
            "last_updated": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "last_status": "updated",
            "last_error": "",
        })
        state_file.write_text(json.dumps(st, ensure_ascii=False, indent=2), encoding="utf-8")
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(f"[{datetime.datetime.now()}] Applied update -> {st['local_version']} build {st['local_build']}\n")
    except Exception as exc:
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(f"[{datetime.datetime.now()}] Apply failed: {exc}\n")

    launch_exe = cfg["launch_exe"]
    main_py = str(app_dir / "main.py")
    args = [launch_exe, main_py] + list(cfg.get("relaunch_args") or [])
    cflags = 0x00000008 | 0x08000000  # DETACHED_PROCESS | CREATE_NO_WINDOW
    subprocess.Popen(args, cwd=str(app_dir), creationflags=cflags)

if __name__ == "__main__":
    main()
'''


def apply_staged_update(stage_root: Path, info: dict, relaunch_args: list[str], shutdown_cb) -> None:
    """Backup live code, spawn detached atomic swapper, and cleanly quit current process."""
    if getattr(sys, "frozen", False):
        raise RuntimeError(settings.bi(
            "التحديث التلقائي للملفات يعمل عند التشغيل عبر Python (python\\pythonw.exe main.py).",
            "Live self-update requires running via Python (python\\pythonw.exe main.py).",
            "La mise à jour directe exige l'exécution via Python (python\\pythonw.exe main.py).",
        ))

    _backup_live_to_prev()
    try:
        BOOT_OK_FILE.unlink(missing_ok=True)
    except OSError:
        pass
    PENDING_FILE.write_text(
        json.dumps({
            "prev_dir": str(PREV_DIR),
            "at": _now_str(),
            "target_version": info.get("latest_version"),
            "target_build": info.get("latest_build"),
            "rollback_attempts": 0,
        }, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    helper = STAGE_DIR / "apply_update.py"
    cfg_file = STAGE_DIR / "apply_cfg.json"
    helper.write_text(_APPLY_SCRIPT, encoding="utf-8")
    launch_exe = _find_python_exe(windowless=True)
    cfg_file.write_text(
        json.dumps({
            "old_pid": os.getpid(),
            "app_dir": str(util.APP_DIR),
            "stage_root": str(stage_root),
            "launch_exe": launch_exe,
            "relaunch_args": list(relaunch_args),
            "latest_version": info.get("latest_version"),
            "latest_build": info.get("latest_build"),
            "latest_sha": info.get("latest_sha"),
            "etag": info.get("etag"),
        }, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    cflags = 0x00000008 | 0x08000000  # DETACHED_PROCESS | CREATE_NO_WINDOW
    subprocess.Popen([launch_exe, str(helper), str(cfg_file)], cwd=str(util.APP_DIR), creationflags=cflags)
    util.info("جاري تطبيق تحديث PC Boost وإعادة التشغيل تلقائياً...")
    shutdown_cb()


def mark_boot_ok() -> None:
    """Confirm updated version booted cleanly and clear pending rollback flag."""
    try:
        BOOT_OK_FILE.write_text(_now_str(), encoding="utf-8")
        PENDING_FILE.unlink(missing_ok=True)
    except OSError:
        pass


def rollback_if_pending_failed() -> bool:
    """If an update was just applied and crashed before mark_boot_ok(), restore data/_update_prev/."""
    if not PENDING_FILE.is_file() or BOOT_OK_FILE.is_file() or not PREV_DIR.is_dir():
        return False
    try:
        pending = json.loads(PENDING_FILE.read_text(encoding="utf-8"))
        attempts = int(pending.get("rollback_attempts", 0))
        if attempts >= 1:
            PENDING_FILE.unlink(missing_ok=True)
            return False
        pending["rollback_attempts"] = attempts + 1
        PENDING_FILE.write_text(json.dumps(pending, ensure_ascii=False, indent=2), encoding="utf-8")

        for fn in MANAGED_FILES:
            sp = PREV_DIR / fn
            if sp.is_file():
                shutil.copy2(sp, util.APP_DIR / fn)
        for dn in MANAGED_DIRS:
            sd = PREV_DIR / dn
            if sd.is_dir():
                shutil.copytree(sd, util.APP_DIR / dn, dirs_exist_ok=True)
        PENDING_FILE.unlink(missing_ok=True)
        _save_state({"last_status": "rolled_back", "last_error": "تم استرجاع النسخة السابقة تلقائياً بعد خطأ إقلاع."})
        util.warn("تمت استعادة النسخة السابقة من PC Boost تلقائياً بعد فشل إقلاع التحديث.")
        return True
    except Exception as e:  # noqa: BLE001
        util.error(f"فشل التراجع التلقائي للتحديث: {e}")
        return False


def run_update_now(relaunch_args: list[str], shutdown_cb, manual: bool = True) -> dict:
    """Check, download, validate, and apply an update if available."""
    if not _UPDATE_LOCK.acquire(blocking=False):
        return {"busy": True, "has_update": False}
    try:
        info = check_update(manual=manual)
        if not info.get("configured") or not info.get("has_update"):
            return info
        if getattr(sys, "frozen", False):
            info["frozen_skip"] = True
            return info
        stage_root = stage_and_validate(info)
        apply_staged_update(stage_root, info, relaunch_args=relaunch_args, shutdown_cb=shutdown_cb)
        info["applying"] = True
        return info
    finally:
        _UPDATE_LOCK.release()


def start_boot_update_worker(notify_cb, relaunch_args: list[str], shutdown_cb) -> None:
    """Boot-only auto-updater: runs ONCE after Windows boot (~15s delay), zero periodic polling."""
    global _BOOT_WORKER_STARTED
    if _BOOT_WORKER_STARTED or getattr(sys, "frozen", False):
        return
    cfg = settings.load()
    if not cfg.get("auto_update_enabled", True) or not is_configured():
        return
    _BOOT_WORKER_STARTED = True

    def _worker() -> None:
        # Wait 15s for Wi-Fi / LAN after Windows logon; if offline, retry at +30s and +60s max.
        for delay in (15.0, 30.0, 60.0):
            time.sleep(delay)
            try:
                cfg_now = settings.load()
                if not cfg_now.get("auto_update_enabled", True) or not is_configured():
                    return
                res = run_update_now(relaunch_args=relaunch_args, shutdown_cb=shutdown_cb, manual=False)
                if res.get("applying"):
                    try:
                        notify_cb(
                            settings.bi(
                                "PC Boost — تحديث تلقائي",
                                "PC Boost — Auto Update",
                                "PC Boost — Mise à jour auto",
                            ),
                            settings.bi(
                                f"تم تحميل التحديث الجديد ({res.get('latest_version')}) وجارٍ تطبيقه…",
                                f"Downloaded update ({res.get('latest_version')}) — applying automatically…",
                                f"Mise à jour ({res.get('latest_version')}) téléchargée — application en cours…",
                            ),
                        )
                    except Exception:
                        pass
                return
            except (urllib.error.URLError, TimeoutError, OSError):
                continue
            except Exception as e:  # noqa: BLE001
                util.warn(f"[تحديث الإقلاع] {e}")
                return

    threading.Thread(target=_worker, daemon=True, name="pcboost-boot-update").start()
