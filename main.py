"""PC Boost launcher.

Usage:
    python main.py                       -> GUI (asks for administrator rights once; registers permanent boot auto-start)
    python main.py --no-admin            -> GUI in limited mode
    python main.py --analyze             -> print a text analysis report (no changes)
    python main.py --activate <mode_id>  -> activate a mode (fast_copy|gaming|max_perf|extreme_turbo)
    python main.py --revert              -> revert the currently active mode
    python main.py --uninstall           -> remove auto-start, weekly maintenance task & desktop shortcut
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import os
import subprocess
import sys
from pathlib import Path


def _report() -> None:
    from pcboost import sysinfo, util

    r = sysinfo.analyze()
    m = r["memory"]
    print(f"OS     : {sysinfo.os_name()}")
    print(f"CPU    : {sysinfo.cpu_name()}")
    print(f"RAM    : {m['percent']}% used, {util.fmt_size(m['avail'])} free of {util.fmt_size(m['total'])}")
    print(f"Power  : {r['power_plan']}")
    print(f"Temp   : ~{util.fmt_size(r['temp_size'])}")
    print(f"Startup: {r['startup_count']} enabled")
    for d in r["disks"]:
        print(f"Disk {d['root']} {d['percent']:.0f}% used, {util.fmt_size(d['free'])} free")
    for g in r["groups"]:
        print(f"Group  : {g['title']} x{g['count']} {util.fmt_size(g['mem'])}")
    print("--- Recommendations ---")
    for sev, text in r["recommendations"]:
        print(f"[{sev}] {text}")


def _run_mode_cli() -> None:
    import tkinter as tk
    from tkinter import messagebox
    from pcboost import backup, modes, util

    root = tk.Tk()
    root.withdraw()
    try:
        if "--revert" in sys.argv:
            res = modes.revert()
            errs = res.get("errors") or []
            msg = f"تم إلغاء «{res['title']}» واستعادة الحالة السابقة."
            if errs:
                msg += "\n\nملاحظات:\n" + "\n".join(errs)
            messagebox.showinfo("PC Boost", msg)
            return

        idx = sys.argv.index("--activate")
        mode_id = sys.argv[idx + 1] if idx + 1 < len(sys.argv) else "extreme_turbo"
        if mode_id not in modes.MODES_BY_ID:
            raise ValueError(f"وضع غير معروف: {mode_id}")
        backup.create_restore_point(f"PC Boost - {mode_id}")
        st = modes.activate(mode_id)
        msg = (
            f"تم تفعيل «{st['title']}» بنجاح!\n\n"
            f"• التعديلات المطبقة: {len(st.get('applied_tweaks', []))} تعديل\n"
            f"• الذاكرة المحررة: {util.fmt_size(st.get('ram_freed', 0))}\n"
            f"• عمليات خاملة مغلقة: {st.get('killed_count', 0)}\n\n"
            "تم حفظ نسخة احتياطية كاملة في data\\backups.\n"
            "لإلغاء الوضع لاحقاً افتح PC Boost ← الأوضاع السريعة ← «إلغاء الوضع».\n"
            "يُنصح بإعادة تشغيل الجهاز لتفعيل كل تعديلات النظام بالكامل."
        )
        if st.get("errors"):
            msg += "\n\nملاحظات:\n" + "\n".join(st["errors"])
        messagebox.showinfo("PC Boost — تم التفعيل", msg)
    except Exception as e:  # noqa: BLE001
        util.exception(f"فشل تنفيذ الوضع: {e}")
        messagebox.showerror("PC Boost", str(e))
    finally:
        root.destroy()


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        k32 = ctypes.windll.kernel32
        h = k32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        try:
            code = wt.DWORD(0)
            if k32.GetExitCodeProcess(h, ctypes.byref(code)):
                return code.value == 259  # STILL_ACTIVE
            return True
        finally:
            k32.CloseHandle(h)
    except Exception:
        return False


def _try_wake_existing(data_dir: Path) -> bool:
    """If PC Boost WebUI is already running in Tray, wake its window without prompting UAC."""
    import time

    alive_file = data_dir / ".alive"
    wake_file = data_dir / ".wake"
    is_running = False
    stale_alive = False
    if alive_file.is_file():
        try:
            raw = alive_file.read_text(encoding="utf-8", errors="replace").strip()
            pid = int(raw.split("|", 1)[0])
            if _pid_alive(pid):
                is_running = True
            else:
                stale_alive = True
        except (OSError, ValueError):
            stale_alive = True
    if not is_running:
        try:
            k32 = ctypes.WinDLL("kernel32", use_last_error=True)
            k32.OpenMutexW.argtypes = [wt.DWORD, wt.BOOL, wt.LPCWSTR]
            k32.OpenMutexW.restype = wt.HANDLE
            k32.CloseHandle.argtypes = [wt.HANDLE]
            h = k32.OpenMutexW(0x00100000, False, "Local\\PCBoostWebUIMutex")
            if h:
                k32.CloseHandle(h)
                is_running = True
        except Exception:
            pass
    if stale_alive and not is_running:
        try:
            alive_file.unlink(missing_ok=True)
        except OSError:
            pass
    if not is_running:
        return False
    try:
        wake_file.write_text("1", encoding="utf-8")
        for _ in range(12):
            if not wake_file.is_file():
                return True
            time.sleep(0.12)
        return True
    except OSError:
        return False


def _run_uninstall_cli() -> None:
    import tkinter as tk
    from tkinter import messagebox
    from pcboost import focus, util

    res = focus.uninstall_integration()
    msg = (
        "تم إيقاف وإلغاء ربط PC Boost مع Windows بنجاح:\n\n"
        "• تم حذف التشغيل التلقائي عند إقلاع Windows (PCBoost_AutoStart + مفتاح Run).\n"
        f"• الصيانة الأسبوعية: {'تمت إزالتها ✓' if res.get('weekly_removed') else 'غير مفعّلة أو لم تُزل'}.\n"
        f"• اختصار سطح المكتب: {'تم حذفه ✓' if res.get('shortcut_removed') else 'غير موجود'}.\n\n"
        "إذا كنت قد طبّقت تعديلات على النظام، افتح البرنامج أولاً واضغط:\n"
        "«النسخ والتراجع ← تراجع عن الكل» قبل حذف المجلد."
    )
    if "--silent" in sys.argv:
        print(msg)
        return
    root = tk.Tk()
    root.withdraw()
    try:
        messagebox.showinfo("PC Boost — إلغاء التشغيل التلقائي", msg)
    finally:
        root.destroy()


def _maybe_offer_install_c() -> bool:
    """Offer transparent Yes/No prompt on first run to install PC Boost into C:\\PC_Boost."""
    import shutil
    from pcboost import settings, util

    target = Path(r"C:\PC_Boost")
    cur = util.APP_DIR.resolve()
    # Skip if already in C:\PC_Boost, inside a dev git repo, or user already declined
    if cur == target.resolve() or (cur / ".git").exists() or (util.DATA_DIR / ".no_install_prompt").is_file():
        return False

    title = settings.bi("تثبيت PC Boost", "Install PC Boost", "Installer PC Boost")
    msg = settings.bi(
        "هل تريد تثبيت PC Boost على القرص C:\\PC_Boost؟\n\n"
        "• نعم (موصى به): ينسخ التطبيق إلى C:\\PC_Boost ويشغّله من هناك.\n"
        "• لا: يشغّل التطبيق مباشرةً من المجلد الحالي فقط.",
        "Install PC Boost to C:\\PC_Boost?\n\n"
        "• Yes (Recommended): Copies PC Boost to C:\\PC_Boost and launches from there.\n"
        "• No: Runs directly from the current folder.",
        "Installer PC Boost dans C:\\PC_Boost ?\n\n"
        "• Oui (Recommandé) : Copie PC Boost dans C:\\PC_Boost et le lance depuis là.\n"
        "• Non : Lance directement depuis le dossier actuel.",
    )
    # MB_YESNO (0x04) | MB_ICONQUESTION (0x20) -> IDYES == 6
    res = ctypes.windll.user32.MessageBoxW(None, msg, title, 0x04 | 0x20)
    if res != 6:
        try:
            (util.DATA_DIR / ".no_install_prompt").write_text("1", encoding="utf-8")
        except OSError:
            pass
        return False

    try:
        target.mkdir(parents=True, exist_ok=True)
        for item in cur.iterdir():
            if item.name in (".git", "__pycache__"):
                continue
            dst = target / item.name
            if item.name == "data" and dst.exists():
                continue  # preserve existing user data/backups
            if item.is_dir():
                shutil.copytree(item, dst, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo"))
            else:
                shutil.copy2(item, dst)
        pyw = target / "python" / "pythonw.exe"
        exe = str(pyw) if pyw.is_file() else sys.executable
        subprocess.Popen([exe, str(target / "main.py")] + sys.argv[1:], cwd=str(target))
        return True
    except Exception as e:  # noqa: BLE001
        util.warn(f"تعذّر التثبيت في C:\\PC_Boost: {e}")
        return False


def main() -> None:
    if sys.platform != "win32":
        print("PC Boost works on Windows only.")
        return
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass

    if "--analyze" in sys.argv:
        _report()
        return

    if "--auto-maint" in sys.argv:
        from pcboost import scheduler

        scheduler.run_auto_maintenance()
        return

    from pcboost import focus, self_update, util

    if "--uninstall" in sys.argv:
        if not util.is_admin() and "--no-admin" not in sys.argv:
            if util.relaunch_as_admin():
                return
        _run_uninstall_cli()
        return

    if "--activate" in sys.argv or "--revert" in sys.argv:
        if not util.is_admin():
            if util.relaunch_as_admin():
                print("تم إرسال طلب صلاحيات المسؤول (UAC) — اضغط «نعم» لإكمال التفعيل.")
                return
            print("تم رفض صلاحيات المسؤول.")
            sys.exit(1)
        _run_mode_cli()
        return

    interactive_open = (
        "--on-boot" not in sys.argv
        and "--minimized" not in sys.argv
        and "--classic" not in sys.argv
        and "--no-wake" not in sys.argv
    )
    if interactive_open and _try_wake_existing(util.DATA_DIR):
        return

    if interactive_open and _maybe_offer_install_c():
        return

    if not util.is_admin() and "--no-admin" not in sys.argv:
        if util.relaunch_as_admin():
            return  # the elevated copy takes over
        sys.argv.append("--no-admin")  # user declined UAC -> continue in limited mode

    if util.is_admin():
        util.enable_admin_privileges()

    try:
        focus.ensure_first_run_setup()
    except Exception as e:  # noqa: BLE001
        util.warn(f"تعذّر إكمال إعداد التشغيل التلقائي لأول مرة: {e}")

    on_boot = "--on-boot" in sys.argv
    if on_boot:
        try:
            from pcboost import modes, processes, ram

            if focus.active_focus():
                focus._save_state(None)  # clear stale PIDs from previous boot
            if modes.active_mode():
                processes.stop_gradle_daemons()
                ram.clean_ram(flush_standby=True)
        except Exception as e:  # noqa: BLE001
            util.warn(f"تعذّر تحديث تعزيزات الإقلاع: {e}")

    # Hide stray Explorer console window when double-clicking main.py directly
    if not getattr(sys, "frozen", False):
        try:
            k32 = ctypes.windll.kernel32
            u32 = ctypes.windll.user32
            pids = (wt.DWORD * 4)()
            if k32.GetConsoleProcessList(pids, 4) == 1:
                hwnd = k32.GetConsoleWindow()
                if hwnd:
                    u32.ShowWindow(hwnd, 0)
        except Exception:
            pass

    minimized = on_boot or "--minimized" in sys.argv
    if "--classic" not in sys.argv:
        from pcboost.webui import server

        if server.find_browser():
            sys.exit(server.run(minimized=minimized, on_boot=on_boot))

    from pcboost import gui

    self_update.mark_boot_ok()
    gui.main(minimized=minimized, on_boot=on_boot)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001
        import traceback

        tb = traceback.format_exc()
        try:
            from pcboost import self_update, util

            util.exception(f"فشل تشغيل PC Boost: {exc}")
            if self_update.rollback_if_pending_failed():
                args = [sys.executable]
                if not getattr(sys, "frozen", False):
                    args.append(str(Path(__file__).resolve()))
                args.extend(sys.argv[1:])
                subprocess.Popen(args, cwd=str(util.APP_DIR))
                sys.exit(0)
        except Exception:
            pass
        ctypes.windll.user32.MessageBoxW(
            None,
            f"تعذّر تشغيل PC Boost:\n{exc}\n\n{tb[-500:]}",
            "PC Boost — خطأ في التشغيل",
            0x10,
        )
        sys.exit(1)
