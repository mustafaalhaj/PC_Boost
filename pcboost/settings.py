"""Settings persistence, Dark/Light themes, EN/AR/FR i18n, icon generator, and GitHub update checker."""
from __future__ import annotations

import json
import os
import struct
import urllib.error
import urllib.request
import zlib
from pathlib import Path

from . import __version__, util

SETTINGS_FILE = util.DATA_DIR / "settings.json"
ASSETS_DIR = util.APP_DIR / "assets"

# Official GitHub repository so all users connect automatically out of the box.
DEFAULT_GITHUB_REPO = "mustafaalhaj/PC_Boost"
DEFAULT_GITHUB_BRANCH = "main"

DEFAULTS: dict = {
    "theme": "dark",               # "dark" | "light"
    "lang": "en",                  # "en" | "ar" | "fr"
    "minimize_to_tray": True,
    "auto_ram_enabled": False,
    "auto_ram_threshold": 85,      # percent
    "auto_ram_cooldown_min": 5,
    "auto_game_enabled": False,
    "custom_games": [],            # extra exe names, e.g. ["mygame.exe"]
    "github_repo": DEFAULT_GITHUB_REPO,
    "auto_update_enabled": True,   # check & apply updates on Windows boot (--on-boot)
}

THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "BG": "#0c1219",
        "PANEL": "#111924",
        "CARD": "#16212f",
        "CARD2": "#1f2e41",
        "BORDER": "#283c52",
        "TEXT": "#e6edf5",
        "MUTED": "#94a8bd",
        "ACCENT": "#4fd1a5",
        "ACCENT_FG": "#071318",
        "TERM_BG": "#090e14",
        "GREEN": "#4fd1a5",
        "YELLOW": "#e9b44c",
        "RED": "#ea687c",
        "ADMIN_BG": "#0e2c26",
        "ADMIN_FG": "#4fd1a5",
        "WARN_BG": "#2b2110",
        "WARN_FG": "#e9b44c",
    },
    "light": {
        "BG": "#edf3f7",
        "PANEL": "#f6f9fc",
        "CARD": "#ffffff",
        "CARD2": "#dee9f2",
        "BORDER": "#c3d4e4",
        "TEXT": "#142230",
        "MUTED": "#52677c",
        "ACCENT": "#0d9488",
        "ACCENT_FG": "#ffffff",
        "TERM_BG": "#e6eef5",
        "GREEN": "#0d9488",
        "YELLOW": "#d97706",
        "RED": "#e11d48",
        "ADMIN_BG": "#d1fae5",
        "ADMIN_FG": "#065f46",
        "WARN_BG": "#fef3c7",
        "WARN_FG": "#92400e",
    },
}

STRINGS: dict[str, dict[str, str]] = {
    "ar": {
        "app_title": "PC Boost — وحدة التحكم والأداء",
        "subtitle": "SYS.TELEMETRY // V4",
        "admin_ok": "● صلاحية النظام: مسؤول",
        "admin_btn": "ترقية لمسؤول",
        "admin_warn": "▲ وضع محدود بدون صلاحيات مسؤول",
        "guide_btn": "الدليل",
        "ready": "النظام جاهز",
        "nav_dash": "01   لوحة التحليل",
        "nav_bench": "02   التقييم والسرعة",
        "nav_modes": "03   الأوضاع السريعة",
        "nav_focus": "04   تركيز الطاقة",
        "nav_proc": "05   العمليات",
        "nav_start": "06   بدء التشغيل",
        "nav_clean": "07   تنظيف النظام",
        "nav_disk": "08   محلل المساحة",
        "nav_dups": "09   الملفات المكررة",
        "nav_perf": "10   تويكات الأداء",
        "nav_priv": "11   الخصوصية والمهام",
        "nav_svc": "12   الخدمات",
        "nav_debloat": "13   إزالة التطبيقات",
        "nav_maint": "14   الصيانة والشبكة",
        "nav_netmon": "15   مراقب الشبكة",
        "nav_updater": "16   تحديث البرامج",
        "nav_hw": "17   العتاد وكسر السرعة",
        "nav_backup": "18   النسخ والتراجع",
        "nav_settings": "19   الإعدادات والأتمتة",
        "tray_open": "فتح PC Boost",
        "tray_ram": "تحرير الذاكرة (RAM) الآن",
        "tray_game": "تفعيل/إلغاء وضع الألعاب",
        "tray_exit": "خروج نهائي",
        "tray_min_title": "PC Boost يعمل في الخلفية",
        "tray_min_msg": "أصبح التطبيق في نافذة صغيرة بجانب الساعة. اضغط الأيقونة أو أعد تشغيل الملف لفتحه وتعديل الإعدادات.",
    },
    "en": {
        "app_title": "PC Boost — Core Command Console",
        "subtitle": "SYS.TELEMETRY // V4",
        "admin_ok": "● ELEVATED: ADMIN",
        "admin_btn": "Elevate Admin",
        "admin_warn": "▲ LIMITED MODE (NO ADMIN)",
        "guide_btn": "Guide",
        "ready": "SYSTEM READY",
        "nav_dash": "01   Telemetry Hub",
        "nav_bench": "02   Health & Bench",
        "nav_modes": "03   Boost Profiles",
        "nav_focus": "04   App Focus Lock",
        "nav_proc": "05   Processes",
        "nav_start": "06   Startup Matrix",
        "nav_clean": "07   Deep Cleaner",
        "nav_disk": "08   Storage Map",
        "nav_dups": "09   Duplicates",
        "nav_perf": "10   Perf Tweaks",
        "nav_priv": "11   Privacy & Tasks",
        "nav_svc": "12   Services",
        "nav_debloat": "13   App Debloater",
        "nav_maint": "14   Repair & DNS",
        "nav_netmon": "15   Net Matrix",
        "nav_updater": "16   Pkg Updater",
        "nav_hw": "17   Hardware & OC",
        "nav_backup": "18   Snapshot & Undo",
        "nav_settings": "19   System Config",
        "tray_open": "Open PC Boost",
        "tray_ram": "Clean RAM Now",
        "tray_game": "Toggle Game Mode",
        "tray_exit": "Exit",
        "tray_min_title": "PC Boost is running in background",
        "tray_min_msg": "Minimized to the System Tray near the clock. Click the icon or launch PC Boost again to restore.",
    },
    "fr": {
        "app_title": "PC Boost — Console de Performance",
        "subtitle": "SYS.TELEMETRY // V1",
        "admin_ok": "● PRIVILÈGES : ADMIN",
        "admin_btn": "Passer en Admin",
        "admin_warn": "▲ MODE LIMITÉ (SANS ADMIN)",
        "guide_btn": "Guide",
        "ready": "SYSTÈME PRÊT",
        "nav_dash": "01   Tableau de bord",
        "nav_bench": "02   Tests & Santé",
        "nav_modes": "03   Modes Boost",
        "nav_focus": "04   Focus Énergie",
        "nav_proc": "05   Processus",
        "nav_start": "06   Démarrage",
        "nav_clean": "07   Nettoyage",
        "nav_disk": "08   Stockage",
        "nav_dups": "09   Doublons",
        "nav_perf": "10   Optimisations",
        "nav_priv": "11   Confidentialité",
        "nav_svc": "12   Services",
        "nav_debloat": "13   Applications",
        "nav_maint": "14   Réparation & DNS",
        "nav_netmon": "15   Réseau",
        "nav_updater": "16   Mises à jour",
        "nav_hw": "17   Matériel & OC",
        "nav_backup": "18   Sauvegardes",
        "nav_settings": "19   Paramètres",
        "tray_open": "Ouvrir PC Boost",
        "tray_ram": "Nettoyer la RAM",
        "tray_game": "Basculer Mode Jeu",
        "tray_exit": "Quitter",
        "tray_min_title": "PC Boost fonctionne en arrière-plan",
        "tray_min_msg": "Réduit en petite icône près de l'horloge. Cliquez sur l'icône ou relancez PC Boost pour l'ouvrir.",
    },
}

_cache: dict | None = None


def load() -> dict:
    global _cache
    if _cache is not None:
        return dict(_cache)
    data = dict(DEFAULTS)
    try:
        with open(SETTINGS_FILE, encoding="utf-8") as f:
            raw = json.load(f)
            if isinstance(raw, dict):
                data.update(raw)
    except (OSError, ValueError):
        pass
    _cache = data
    return dict(data)


def save(updates: dict) -> dict:
    global _cache
    cur = load()
    cur.update(updates)
    tmp = SETTINGS_FILE.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cur, f, ensure_ascii=False, indent=2)
    os.replace(tmp, SETTINGS_FILE)
    _cache = cur
    return dict(cur)


def palette() -> dict[str, str]:
    t = load().get("theme", "dark")
    return THEMES.get(t, THEMES["dark"])


def lang() -> str:
    l = load().get("lang", "en")
    return l if l in STRINGS else "en"


def is_rtl() -> bool:
    return lang() == "ar"


def tr(key: str) -> str:
    return STRINGS[lang()].get(key, STRINGS["en"].get(key, key))


def bi(ar: str, en: str, fr: str | None = None) -> str:
    cur = lang()
    if cur == "ar":
        return ar
    if cur == "fr":
        return fr or en
    return en


def tx(text: str) -> str:
    """Translate Arabic UI strings to English or French when active language != 'ar'."""
    cur = lang()
    if cur == "ar" or not text:
        return text
    if cur == "fr":
        from . import i18n_fr

        return i18n_fr.translate(text)
    from . import i18n_en

    return i18n_en.translate(text)


_PLAN_MAP: dict[str, tuple[str, str, str]] = {
    "balanced": ("متوازن", "Balanced", "Équilibré"),
    "متوازن": ("متوازن", "Balanced", "Équilibré"),
    "équilibré": ("متوازن", "Balanced", "Équilibré"),
    "high performance": ("أداء عالٍ", "High Performance", "Performances élevées"),
    "أداء عالٍ": ("أداء عالٍ", "High Performance", "Performances élevées"),
    "الأداء العالي": ("أداء عالٍ", "High Performance", "Performances élevées"),
    "performances élevées": ("أداء عالٍ", "High Performance", "Performances élevées"),
    "ultimate performance": ("الأداء الفائق", "Ultimate Performance", "Performances ultimes"),
    "الأداء الفائق": ("الأداء الفائق", "Ultimate Performance", "Performances ultimes"),
    "performances ultimes": ("الأداء الفائق", "Ultimate Performance", "Performances ultimes"),
    "power saver": ("توفير الطاقة", "Power Saver", "Économie d'énergie"),
    "توفير الطاقة": ("توفير الطاقة", "Power Saver", "Économie d'énergie"),
    "économie d'énergie": ("توفير الطاقة", "Power Saver", "Économie d'énergie"),
}


def tx_plan(name: str | None) -> str:
    """Translate common Windows power plan names into the active UI language."""
    if not name:
        return "—"
    hit = _PLAN_MAP.get(name.strip().lower())
    if hit:
        return bi(*hit)
    return tx(name)


_SCHED_STATE_MAP: dict[str, tuple[str, str, str]] = {
    "ready": ("جاهز", "Ready", "Prêt"),
    "running": ("قيد التشغيل", "Running", "En cours"),
    "disabled": ("معطّل", "Disabled", "Désactivé"),
    "queued": ("في الانتظار", "Queued", "En file d'attente"),
    "غير مفعّلة": ("غير مفعّلة", "Not scheduled", "Non planifiée"),
}


def tx_sched_state(state: str | None) -> str:
    if not state:
        return "—"
    hit = _SCHED_STATE_MAP.get(state.strip().lower())
    if hit:
        return bi(*hit)
    return tx(state)


# =========================================================================== Programmatic icon.ico
def _make_png_rgba(size: int) -> bytes:
    """Render a crisp rounded gradient badge with a white lightning bolt as PNG bytes (stdlib only)."""
    raw = bytearray()
    cx = cy = (size - 1) / 2.0
    rad = size * 0.44
    corner = size * 0.22

    # Lightning bolt polygon in normalized [0..1] coordinates
    bolt = [
        (0.56, 0.14), (0.28, 0.54), (0.48, 0.54),
        (0.41, 0.86), (0.73, 0.44), (0.52, 0.44),
    ]

    def in_poly(x: float, y: float) -> bool:
        inside = False
        n = len(bolt)
        for i in range(n):
            x1, y1 = bolt[i]
            x2, y2 = bolt[(i + 1) % n]
            if (y1 > y) != (y2 > y):
                xi = (x2 - x1) * (y - y1) / (y2 - y1) + x1
                if x < xi:
                    inside = not inside
        return inside

    for y in range(size):
        raw.append(0)  # filter type 0
        ny = (y + 0.5) / size
        for x in range(size):
            nx = (x + 0.5) / size
            # Rounded square SDF
            dx = max(abs(x - cx) - (rad - corner), 0.0)
            dy = max(abs(y - cy) - (rad - corner), 0.0)
            dist = (dx * dx + dy * dy) ** 0.5 - corner
            if dist > 1.0:
                raw.extend((0, 0, 0, 0))
                continue
            alpha = 255 if dist <= 0 else int(max(0.0, min(1.0, 1.0 - dist)) * 255)
            if in_poly(nx, ny):
                raw.extend((255, 255, 255, alpha))
            else:
                # Diagonal blue -> purple gradient
                t = (nx + ny) * 0.5
                r = int(37 + (139 - 37) * t)
                g = int(99 + (92 - 99) * t)
                b = int(235 + (246 - 235) * t)
                raw.extend((r, g, b, alpha))

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    idat = zlib.compress(bytes(raw), 9)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


def ensure_icon() -> Path:
    """Create assets/icon.ico (16, 32, 64 px PNG-encoded ICO) if missing and return its path."""
    for base in (util.APP_DIR, util.BUNDLE_DIR):
        p = base / "assets" / "icon.ico"
        if p.is_file():
            return p
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    ico_path = ASSETS_DIR / "icon.ico"
    sizes = (16, 32, 64)
    pngs = [_make_png_rgba(s) for s in sizes]
    header = struct.pack("<HHH", 0, 1, len(sizes))
    offset = 6 + 16 * len(sizes)
    entries = bytearray()
    for s, data in zip(sizes, pngs):
        entries.extend(struct.pack("<BBBBHHII", s if s < 256 else 0, s if s < 256 else 0, 0, 0, 1, 32, len(data), offset))
        offset += len(data)
    with open(ico_path, "wb") as f:
        f.write(header + bytes(entries) + b"".join(pngs))
    return ico_path


# =========================================================================== GitHub Release Update Checker
def _parse_ver(v: str) -> tuple[int, ...]:
    nums = []
    for part in v.strip().lstrip("vV").split("."):
        digits = "".join(ch for ch in part if ch.isdigit())
        nums.append(int(digits) if digits else 0)
    return tuple(nums)


def normalize_github_repo(raw: str | None) -> str:
    """Normalize 'https://github.com/owner/repo(.git)' or 'owner/repo' -> 'owner/repo'."""
    s = (raw or "").strip().strip("/")
    if not s:
        return ""
    for prefix in ("https://github.com/", "http://github.com/", "github.com/"):
        if s.lower().startswith(prefix):
            s = s[len(prefix):]
            break
    if s.lower().endswith(".git"):
        s = s[:-4]
    parts = [p for p in s.split("/") if p]
    if len(parts) >= 2:
        return f"{parts[0]}/{parts[1]}"
    return ""


def effective_github_repo(repo: str | None = None) -> str:
    cand = normalize_github_repo(repo) if repo is not None else ""
    if cand:
        return cand
    saved = normalize_github_repo(str(load().get("github_repo", "")))
    if saved:
        return saved
    return normalize_github_repo(DEFAULT_GITHUB_REPO)


def check_github_update(repo: str | None = None) -> dict:
    """Check GitHub Releases API for a newer version. Repo format: 'owner/repo'."""
    repo = effective_github_repo(repo)
    if not repo or "/" not in repo:
        raise ValueError("أدخل اسم مستودع GitHub بصيغة: owner/repo (مثال: mustafa/pc-boost)")
    url = f"https://api.github.com/repos/{repo}/releases/latest"
    req = urllib.request.Request(url, headers={"User-Agent": f"PCBoost/{__version__}", "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise RuntimeError("لم يتم العثور على إصدار (Release) في هذا المستودع على GitHub.")
        raise RuntimeError(f"خطأ من GitHub API ({e.code}).")
    except Exception as e:  # noqa: BLE001
        raise RuntimeError(f"تعذر الاتصال بـ GitHub: {e}")

    tag = str(data.get("tag_name") or "").strip()
    html_url = str(data.get("html_url") or f"https://github.com/{repo}/releases")
    notes = str(data.get("body") or "")[:600]
    has_update = _parse_ver(tag) > _parse_ver(__version__)
    util.info(f"فحص تحديثات GitHub ({repo}): الحالي {__version__}، الأحدث {tag or 'غير محدد'}.")
    return {
        "current": __version__,
        "latest": tag or __version__,
        "has_update": has_update,
        "url": html_url,
        "notes": notes,
    }
