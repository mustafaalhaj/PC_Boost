"""Software Updater powered by Windows Package Manager (winget)."""
from __future__ import annotations

import re
import shutil

from . import util


def is_available() -> bool:
    return shutil.which("winget") is not None


def _parse_winget_table(text: str) -> list[dict]:
    """Parse winget upgrade table output regardless of English/Arabic UI language."""
    lines = [ln.rstrip("\r") for ln in text.splitlines()]
    # Find the dashed separator line (e.g. "-----------------------------------------")
    sep_idx = -1
    for i, ln in enumerate(lines):
        s = ln.strip()
        if len(s) >= 20 and set(s) == {"-"}:
            sep_idx = i
            break
    if sep_idx <= 0:
        return []

    header = lines[sep_idx - 1]
    # Locate column start indices from header words separated by >=2 spaces.
    cols = [m.start() for m in re.finditer(r"(?:^|\s{2,})(\S)", header)]
    # Better: find starts of non-space groups separated by >=2 spaces
    starts = []
    i = 0
    n = len(header)
    while i < n:
        if header[i] != " ":
            if i == 0 or (i >= 2 and header[i - 1] == " " and header[i - 2] == " "):
                starts.append(i)
            while i < n and header[i] != " ":
                i += 1
        else:
            i += 1

    items = []
    for ln in lines[sep_idx + 1:]:
        s = ln.strip()
        if not s:
            continue
        # Stop at footer summary line (e.g., "12 upgrades available." or Arabic summary)
        if "upgrades available" in s.lower() or "ترقيات متوفرة" in s or "تحديثات متوفرة" in s or "explicit targeting" in s.lower():
            break
        if len(starts) >= 4:
            parts = []
            for idx, st in enumerate(starts):
                end = starts[idx + 1] if idx + 1 < len(starts) else len(ln)
                parts.append(ln[st:end].strip() if st < len(ln) else "")
        else:
            parts = re.split(r"\s{2,}", s)
        if len(parts) < 4:
            continue
        name, pkg_id, ver, avail = parts[0], parts[1], parts[2], parts[3]
        source = parts[4] if len(parts) >= 5 else "winget"
        if not pkg_id or " " in pkg_id or pkg_id.startswith("-"):
            continue
        items.append({
            "name": name,
            "id": pkg_id,
            "version": ver,
            "available": avail,
            "source": source,
        })
    return items


def check_updates() -> list[dict]:
    if not is_available():
        raise RuntimeError("أداة winget غير مثبتة على هذا الجهاز.")
    r = util.run(
        ["winget", "upgrade", "--accept-source-agreements", "--disable-interactivity"],
        timeout=120,
        encoding="utf-8",
    )
    items = _parse_winget_table(r.out)
    util.info(f"فحص تحديثات البرامج (winget): تم العثور على {len(items)} تحديث متاح.")
    return items


def upgrade_package(pkg_id: str, name: str = "") -> tuple[bool, str]:
    if not is_available():
        raise RuntimeError("أداة winget غير متوفرة.")
    util.info(f"جاري تحديث {name or pkg_id}...")
    r = util.run(
        [
            "winget", "upgrade", "--id", pkg_id, "-e", "--silent",
            "--accept-package-agreements", "--accept-source-agreements", "--disable-interactivity",
        ],
        timeout=600,
        encoding="utf-8",
    )
    if r.ok:
        util.info(f"تم تحديث {name or pkg_id} بنجاح.")
    else:
        util.warn(f"لم يكتمل تحديث {name or pkg_id}: {r.text[:200]}")
    return r.ok, r.text
