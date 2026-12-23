"""Fast 3-stage Duplicate File Finder (Size -> Quick 16KB Hash -> Full SHA-256).

Skips Windows/Program Files and symbolic links/junctions for safety.
"""
from __future__ import annotations

import hashlib
import os
import stat
import time

from . import util

REPARSE = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
SKIP_DIRS = {
    "windows", "program files", "program files (x86)", "programdata",
    "$recycle.bin", "system volume information", "recovery", "winsxs",
    ".git", "node_modules", "__pycache__",
}


def _quick_hash(path: str, size: int) -> str | None:
    try:
        h = hashlib.blake2b(digest_size=16)
        with open(path, "rb") as f:
            h.update(f.read(8192))
            if size > 16384:
                f.seek(max(0, size - 8192))
                h.update(f.read(8192))
        return h.hexdigest()
    except OSError:
        return None


def _full_hash(path: str) -> str | None:
    try:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            while True:
                buf = f.read(1024 * 1024)
                if not buf:
                    break
                h.update(buf)
        return h.hexdigest()
    except OSError:
        return None


def find_duplicates(
    root: str,
    min_size_kb: int = 100,
    stop=lambda: False,
    progress=None,
) -> dict:
    """Scan root for exact byte-for-byte duplicate files."""
    root = os.path.abspath(root)
    min_bytes = max(1, int(min_size_kb)) * 1024
    t0 = time.time()
    last_cb = t0

    # Stage 1: group by exact size
    by_size: dict[int, list[str]] = {}
    scanned = 0
    stack = [root]

    while stack:
        if stop():
            break
        cur = stack.pop()
        try:
            it = os.scandir(cur)
        except OSError:
            continue
        with it:
            for e in it:
                try:
                    st = e.stat(follow_symlinks=False)
                except OSError:
                    continue
                if st.st_file_attributes & REPARSE:
                    continue
                if e.is_dir(follow_symlinks=False):
                    if e.name.lower() in SKIP_DIRS:
                        continue
                    stack.append(e.path)
                else:
                    scanned += 1
                    if st.st_size >= min_bytes:
                        by_size.setdefault(st.st_size, []).append(e.path)
        if progress and (time.time() - last_cb >= 0.25):
            last_cb = time.time()
            progress(f"مرحلة 1/3 — فحص الملفات: {scanned:,} ملف...")

    size_cands = [(sz, paths) for sz, paths in by_size.items() if len(paths) >= 2]

    # Stage 2: quick head+tail hash
    by_quick: dict[tuple[int, str], list[str]] = {}
    for i, (sz, paths) in enumerate(size_cands):
        if stop():
            break
        for p in paths:
            qh = _quick_hash(p, sz)
            if qh:
                by_quick.setdefault((sz, qh), []).append(p)
        if progress and (time.time() - last_cb >= 0.25):
            last_cb = time.time()
            progress(f"مرحلة 2/3 — مطابقة سريعة ({i + 1}/{len(size_cands)})...")

    quick_cands = [(sz, paths) for (sz, _qh), paths in by_quick.items() if len(paths) >= 2]

    # Stage 3: full SHA-256 verification
    groups: list[dict] = []
    for i, (sz, paths) in enumerate(quick_cands):
        if stop():
            break
        by_sha: dict[str, list[str]] = {}
        for p in paths:
            fh = _full_hash(p)
            if fh:
                by_sha.setdefault(fh, []).append(p)
        for sha, exact_paths in by_sha.items():
            if len(exact_paths) >= 2:
                # Sort oldest / shortest path first as the "original" to keep
                exact_paths.sort(key=lambda x: (len(x), x.lower()))
                groups.append({
                    "hash": sha[:12],
                    "size": sz,
                    "wasted": sz * (len(exact_paths) - 1),
                    "files": exact_paths,
                })
        if progress and (time.time() - last_cb >= 0.25):
            last_cb = time.time()
            progress(f"مرحلة 3/3 — تحقق SHA-256 ({i + 1}/{len(quick_cands)})...")

    groups.sort(key=lambda g: g["wasted"], reverse=True)
    total_wasted = sum(g["wasted"] for g in groups)
    elapsed = time.time() - t0
    util.info(
        f"فحص المكررات ({root}): تم فحص {scanned:,} ملف — {len(groups)} مجموعة مكررة "
        f"(مساحة مهدرة: {util.fmt_size(total_wasted)}) في {elapsed:.1f} ث."
    )
    return {
        "root": root,
        "scanned": scanned,
        "groups": groups,
        "wasted": total_wasted,
        "elapsed": elapsed,
        "cancelled": stop(),
    }
