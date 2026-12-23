"""Fast disk space analyzer (largest folders, largest files, file-type breakdown) + safe Recycle Bin delete."""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import heapq
import os
import stat
import time

from . import util

REPARSE = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)

CATEGORIES = {
    "فيديو": {".mp4", ".mkv", ".avi", ".mov", ".wmv", ".webm", ".flv", ".ts", ".m4v"},
    "أرشيف ومضغوط": {".zip", ".rar", ".7z", ".tar", ".gz", ".xz", ".bz2", ".cab"},
    "برامج وأنظمة (ISO/EXE/APK)": {".iso", ".img", ".exe", ".msi", ".apk", ".xapk", ".ova", ".vmdk", ".vhdx", ".wim"},
    "صور وتصميم": {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".psd", ".ai", ".svg", ".raw", ".heic"},
    "صوتيات": {".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a", ".wma"},
    "مستندات وكتب": {".pdf", ".docx", ".doc", ".xlsx", ".pptx", ".epub", ".txt", ".csv"},
}
_EXT_TO_CAT = {ext: cat for cat, exts in CATEGORIES.items() for ext in exts}


def scan_path(root: str, top_files: int = 50, top_folders: int = 30,
              stop=lambda: False, progress=None) -> dict:
    """Walk root quickly using os.scandir without following symlinks/junctions."""
    root = os.path.abspath(root)
    t0 = time.time()
    last_cb = t0
    total_size = 0
    total_files = 0
    total_dirs = 0
    skipped = 0

    # Immediate child folder sizes under root (plus "(ملفات مباشرة)" for files directly in root).
    child_sizes: dict[str, int] = {}
    child_files: dict[str, int] = {}
    cat_sizes: dict[str, int] = {}
    heap: list[tuple[int, str, float]] = []  # min-heap of (size, path, mtime)

    # Iterative DFS carrying which top-level child bucket we are inside.
    stack: list[tuple[str, str]] = [(root, "")]

    while stack:
        if stop():
            break
        cur, bucket = stack.pop()
        try:
            it = os.scandir(cur)
        except OSError:
            skipped += 1
            continue
        with it:
            for e in it:
                try:
                    st = e.stat(follow_symlinks=False)
                except OSError:
                    skipped += 1
                    continue
                if st.st_file_attributes & REPARSE:
                    continue
                if e.is_dir(follow_symlinks=False):
                    total_dirs += 1
                    sub_bucket = e.path if not bucket else bucket
                    stack.append((e.path, sub_bucket))
                else:
                    sz = st.st_size
                    total_size += sz
                    total_files += 1
                    b = bucket or root
                    child_sizes[b] = child_sizes.get(b, 0) + sz
                    child_files[b] = child_files.get(b, 0) + 1
                    ext = os.path.splitext(e.name)[1].lower()
                    cat = _EXT_TO_CAT.get(ext, "أخرى")
                    cat_sizes[cat] = cat_sizes.get(cat, 0) + sz
                    if len(heap) < top_files:
                        heapq.heappush(heap, (sz, e.path, st.st_mtime))
                    elif sz > heap[0][0]:
                        heapq.heapreplace(heap, (sz, e.path, st.st_mtime))
        if progress:
            now = time.time()
            if now - last_cb >= 0.25:
                last_cb = now
                progress(total_files, total_size, cur)

    folders = sorted(
        [
            {
                "path": p,
                "name": "(ملفات مباشرة في المجلد)" if p == root else os.path.basename(p),
                "size": s,
                "files": child_files.get(p, 0),
                "pct": (s * 100.0 / total_size) if total_size else 0.0,
                "is_dir": p != root,
            }
            for p, s in child_sizes.items()
        ],
        key=lambda x: x["size"],
        reverse=True,
    )[:top_folders]

    largest = [
        {"size": sz, "path": p, "name": os.path.basename(p), "mtime": mt}
        for sz, p, mt in sorted(heap, key=lambda x: x[0], reverse=True)
    ]

    cats = sorted(
        [{"name": k, "size": v, "pct": (v * 100.0 / total_size) if total_size else 0.0} for k, v in cat_sizes.items()],
        key=lambda x: x["size"],
        reverse=True,
    )

    elapsed = time.time() - t0
    util.info(f"تحليل المساحة ({root}): {util.fmt_size(total_size)} في {total_files:,} ملف ({elapsed:.1f} ث).")
    return {
        "root": root,
        "total_size": total_size,
        "total_files": total_files,
        "total_dirs": total_dirs,
        "skipped": skipped,
        "elapsed": elapsed,
        "cancelled": stop(),
        "folders": folders,
        "files": largest,
        "categories": cats,
    }


# --------------------------------------------------------------------------- safe Recycle Bin delete
class _SHFILEOPSTRUCTW(ctypes.Structure):
    _fields_ = [
        ("hwnd", wt.HWND),
        ("wFunc", wt.UINT),
        ("pFrom", wt.LPCWSTR),
        ("pTo", wt.LPCWSTR),
        ("fFlags", wt.WORD),
        ("fAnyOperationsAborted", wt.BOOL),
        ("hNameMappings", ctypes.c_void_p),
        ("lpszProgressTitle", wt.LPCWSTR),
    ]


FO_DELETE = 3
FOF_SILENT = 0x0004
FOF_NOCONFIRMATION = 0x0010
FOF_ALLOWUNDO = 0x0040
FOF_NOERRORUI = 0x0400

# Hard guardrail: never send OS root or system directories to Recycle Bin.
_FORBIDDEN = {
    "c:\\", "c:\\windows", "c:\\program files", "c:\\program files (x86)", "c:\\programdata", "c:\\users",
}


def send_to_recycle_bin(path: str) -> bool:
    """Move a file or folder to the Windows Recycle Bin (recoverable)."""
    norm = os.path.normpath(os.path.abspath(path)).lower()
    if norm in _FORBIDDEN or norm.startswith("c:\\windows\\"):
        raise PermissionError("محمي: لا يمكن حذف مجلدات النظام من هذه الأداة.")
    op = _SHFILEOPSTRUCTW()
    op.wFunc = FO_DELETE
    op.pFrom = os.path.abspath(path) + "\0\0"  # double-null terminated
    op.fFlags = FOF_ALLOWUNDO | FOF_NOCONFIRMATION | FOF_SILENT | FOF_NOERRORUI
    rc = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op))
    if rc != 0 or op.fAnyOperationsAborted:
        raise OSError(f"فشل نقل العنصر إلى سلة المحذوفات (رمز الخطأ {rc}).")
    util.info(f"تم النقل إلى سلة المحذوفات: {path}")
    return True
