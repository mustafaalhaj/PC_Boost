<div align="center">

# ⚡ PC Boost — Windows 10 / 11 Performance, Focus & Hardware Suite

**Engineered by Mustafa Alhaj Mustafa** · [@mustafa.alhaj.mustafa](https://instagram.com/mustafa.alhaj.mustafa)

![Platform](https://img.shields.io/badge/Platform-Windows%2010%20%2F%2011-0078D6?style=for-the-badge&logo=windows)
![Python](https://img.shields.io/badge/Python-3.10%2B%20Stdlib%20Only-4fd1a5?style=for-the-badge&logo=python&logoColor=white)
![Version](https://img.shields.io/badge/Version-v1.1.2-56b6f7?style=for-the-badge)
![Languages](https://img.shields.io/badge/UI-EN%20%7C%20AR%20%7C%20FR-e9b44c?style=for-the-badge)

*A zero-dependency Windows optimization & hardware telemetry toolkit built purely on the Python 3 standard library — featuring a modern local Web UI, **68 reversible system tweaks**, **6 progressive Boost Profiles**, **App Focus Lock**, **100% NVIDIA GPU Fan control**, **0.5 ms Kernel Timer**, **permanent silent boot startup**, and **safe boot-only GitHub auto-updates**.*

[Screenshots](#-screenshots) · [Quick Start](#-quick-start-run-once--permanent-auto-start) · [Features & Modules](#-all-14-modules) · [Auto-Update](#-github-boot-only-auto-update) · [Stop & Uninstall](#-how-to-stop-disable-or-uninstall-safely) · [الدليل بالعربية](#-الدليل-السريع-بالعربية)

</div>

---

## 📸 Screenshots

### Control Hub — Live Telemetry, Health Score & One-Tap Boost
![Control Hub](docs/screenshots/01-dashboard.png)

### Boost Profiles — 6 Progressive One-Click Optimization Packs
![Boost Profiles](docs/screenshots/02-boost-modes.png)

### Hardware & OC — Live CPU/GPU/RAM Telemetry, 100% Fans & 0.5 ms Kernel Timer
![Hardware and Overclock](docs/screenshots/03-hardware-oc.png)

### System Tweaks — 68 Reversible Performance, Privacy & Service Tweaks
![System Tweaks](docs/screenshots/04-tweaks.png)

### Focus Lock — Dedicate CPU, GPU, Disk I/O & RAM to One Active App
![Focus Lock](docs/screenshots/05-focus-lock.png)

### Settings — Theme, Languages (EN / AR / FR), Automation, Weekly Maintenance & GitHub Auto-Update
![Settings and GitHub Auto-Update](docs/screenshots/06-settings.png)

---

## 🚀 Quick Start (Run Once → Permanent Auto-Start)

1. Download or clone this repository:
   ```bat
   git clone https://github.com/mustafaalhaj/PC_Boost.git
   cd PC_Boost
   ```
   *(Or click **Code → Download ZIP** and extract it to a permanent folder such as `C:\PC_Boost`.)*

2. Launch PC Boost **once** — **Python 3.12 is already bundled & officially signed by Python Software Foundation inside `python\` (no Python installation required & zero unsigned `.exe` files!)**:
   - **Option A (1 Click):** Extract the full ZIP folder and **double-click `Start_PC_Boost.bat`**.
   - **Option B (Terminal — PowerShell or CMD, zero SmartScreen `.bat` prompt):** Right-click inside the folder → **Open in Terminal** → run:
   ```powershell
   Start-Process .\Start_PC_Boost.bat -Verb RunAs
   ```
   *(Or directly via the officially signed Python executable as Administrator: `Start-Process .\python\pythonw.exe -ArgumentList "main.py" -Verb RunAs`.)*
   - **Single First-Run UAC Prompt:** Requests Administrator elevation **once** on initial setup to enable all Win32 privileges (`SeDebugPrivilege`, `SeIncreaseBasePriorityPrivilege`, `SeProfileSingleProcessPrivilege`, etc.).
   - **Permanent Silent Boot Startup:** Registers the Windows Task Scheduler task `PCBoost_AutoStart` (`AtLogOn`, `RunLevel Highest`, battery-friendly laptop power settings, no 72-hour execution timeout) and creates a Desktop shortcut (`PC Boost.lnk`).
   - **After First Launch:** Every time Windows starts, PC Boost launches quietly into the System Tray with full privileges and **zero repeated UAC prompts**. Clicking the Desktop shortcut while PC Boost is in the Tray wakes the window immediately without triggering UAC.

> 💡 **Interactive Browser Guide:** Open [`PCBoost_Guide.html`](PCBoost_Guide.html) or [`دليل PC Boost.html`](دليل%20PC%20Boost.html) in any browser for a searchable English/Arabic/French interactive manual with live screenshots and one-click copyable commands.

---

## 🔄 GitHub Boot-Only Auto-Update

PC Boost is pre-connected to **`mustafaalhaj/PC_Boost`** (`branch: main`) and updates its Python code cleanly without polling while you game or work:

- **Boot-Only Check:** Runs **once** after Windows startup (`--on-boot`, ~15 seconds after logon so Wi-Fi/LAN stabilizes, with at most 2 quick offline retries before stopping completely until the next boot).
- **Lightweight Detection:** Checks [`version.json`](version.json) (`version` + `build`) and latest commit `ETag` (`304 Not Modified` does not consume GitHub API rate limits).
- **Zero-Breakage Safety Pipeline:**
  1. Downloads to an isolated staging directory (`data/_update_stage/`) with Zip-Slip path validation.
  2. Verifies required entrypoints and compiles every staged `.py` file via Python `compile()` **before touching any live file**.
  3. **Strict User-Data Protection:** Never modifies or deletes `data/` (your settings, `journal.json`, `.reg` backups, logs) or `python/`.
  4. Saves a rollback snapshot to `data/_update_prev/`. If a new version ever fails to boot before `mark_boot_ok()`, PC Boost automatically restores the previous working version and relaunches.
- **Full User Control:** Open **Settings → GitHub Auto-Update** anytime to toggle boot auto-updates ON/OFF or click **Check & Update Now** manually.

---

## 🎯 6 One-Click Boost Profiles (All Fully Reversible)

| # | Profile | Admin | What It Does |
|---|---------|-------|--------------|
| 1 | **Safe Pack** (`max_perf`) | Yes | All recommended safe performance, privacy & service tweaks + stops idle Gradle daemons + purges RAM/Standby |
| 2 | **Balanced Pro Pack** (`balanced_pro`) | Yes | Safe Pack + NTFS/NVMe tuning, HAGS, DirectX Flip VRR, MPO Off, MMCSS Pro, USB/NIC power saving Off, background browsers Off |
| 3 | **Fast Copy Pro Mode** (`fast_copy`) | No* | Pauses OneDrive & torrent clients, pauses Windows Search (`WSearch`), expands NTFS cache & flushes RAM for huge transfers |
| 4 | **Gaming Pro Pack** (`gaming`) | Yes | Ultimate Power Plan, Turbo Aggressive, EPP=0, P+E unparking, GPU MSI High, HAGS, ASPM Off, 0.5 ms kernel timer, Raw 1:1 mouse, Nagle Off, TCP Pro |
| 5 | **Ultra Max Everything** (`ultra_max`) | Yes | Combines Safe + Balanced + Gaming + `NoPagingExecutive`, `IoPageLockLimit` 128 MB, NVMe NoIdle, `TdrDelay` 10s, 0.5 ms timer |
| 6 | **Extreme Turbo 🔥** (`extreme_turbo`) | Yes | Maximum performance: C-States Off, IRQ8 priority, Memory Compression Off, NVIDIA boost clock lock, optional **100% GPU Fans** + 0.5 ms timer |

Every profile exports a full backup first and provides a one-click **Revert & Restore** button.

---

## 🧩 All 14 Modules

| Module | Description |
|--------|-------------|
| **01. Control Hub** | Animated CPU/RAM/Disk/Net Orb, transparent 0–100 System Health Score, tailored insights, and one-tap **Boost Now**. |
| **02. Boost Profiles** | 6 progressive optimization packs with full one-click rollback. |
| **03. Tweaks (68 Tweaks)** | 45 Performance + 13 Privacy + 10 Service tweaks categorized into Safe / Advanced / Pro with individual toggle & undo. |
| **04. Hardware & OC** | Live CPU, motherboard, BIOS, RAM (XMP/EXPO) & GPU sensors, hardware capability checks (locked CPUs are never overclocked), direct `nvapi64.dll` **100% GPU Fan control**, Active Cooling (`SYSCOOLPOL`), and **0.5 ms Kernel Timer** (`NtSetTimerResolution`). |
| **05. Focus Lock** | Dedicate CPU priority, GPU/Disk I/O, EcoQoS background throttling, RAM trim & 0.5 ms timer to one active app — plus **Auto-Focus Watchlist** from the System Tray. |
| **06. Processes** | Groups heavy processes (Java/Gradle, OneDrive, Torrents, Browsers) with strict system & antivirus protection. |
| **07. Startup Matrix** | Enable/disable startup items via official Windows `StartupApproved` flags without deleting entries. |
| **08. Deep Cleaner** | 13 safe cleanup targets (Windows/User Temp, browser caches, GPU shader caches, update cache, crash dumps, Recycle Bin). |
| **09. Storage Map & Duplicates** | Drill-down largest folder/file analyzer + exact byte-for-byte **SHA-256 Duplicate Finder** (keeps 1 original, recycles extras). |
| **10. Net Matrix & Firewall** | Real-time download/upload charts, active app connections with one-click Windows Firewall blocking, DNS latency benchmark/switcher, and TCP/Winsock repair. |
| **11. Apps & Updates** | Safe Windows 10/11 App Debloater (27 curated UWP apps with restore) + `winget` software updater. |
| **12. Bench & Repair** | Real 128 MB Read/Write/Small-Files/CPU Speed Benchmark with history, HTML system report export, S.M.A.R.T. disk health, **SSD TRIM**, and **SFC / DISM** repair. |
| **13. Snapshot & Undo** | Windows System Restore points, complete per-tweak rollback via `data/journal.json`, `.reg` exports in `data/backups/`, JSON profile export/import, and **Undo All**. |
| **14. Settings & Automation** | Dark/Light themes, live **EN / AR / FR** switching, Low-Motion mode, System Tray, Auto-Start, Auto RAM Cleaner, Auto Game Mode detector, Weekly Maintenance Scheduler, and GitHub Boot Auto-Update. |

---

## 💻 CLI Usage

```bat
.\Start_PC_Boost.bat                         :: Launch Web UI (first run registers permanent auto-start)
.\python\pythonw.exe main.py                 :: Direct launch via bundled signed Python 3.12
python\pythonw.exe main.py              :: Launch silently using bundled portable Python
.\Start_PC_Boost.bat --analyze                :: Print text system analysis & health report
.\python\python.exe main.py --activate extreme_turbo :: Activate a boost mode from CLI (gaming|max_perf|extreme_turbo)
.\python\python.exe main.py --revert                 :: Revert the active boost mode
.\Start_PC_Boost.bat --uninstall              :: Remove auto-start, weekly task & Desktop shortcut
.\python\pythonw.exe main.py --classic        :: Launch classic Tkinter GUI
.\python\pythonw.exe main.py --no-admin       :: Run in limited mode without UAC
.\python\pythonw.exe main.py --on-boot        :: Start minimized in Tray + run boot update check
```

---

## 🛑 How to Stop, Disable, or Uninstall Safely

PC Boost gives you complete, transparent control at every step:

### 1. Stop Background Execution (Exit Completely)
Clicking `✕` minimizes PC Boost to the System Tray so Auto-Focus & Auto-RAM keep working. To exit completely:
- **System Tray:** Right-click the PC Boost icon near the Windows clock → click **Exit**.
- **In-App:** Go to **Settings** → click **Quit App**.
- **Disable Tray Minimize:** Turn off **Minimize to system tray on close** in **Settings**.

### 2. Disable Windows Auto-Start or GitHub Auto-Update
- **In-App:** Open **Settings** and toggle OFF **Start automatically with Windows** (your opt-out is saved in `data/.autostart_disabled` so PC Boost will never re-enable itself) and/or toggle OFF **Auto-check & update on Windows boot only**.
- **Disable Weekly Maintenance:** **Settings → Weekly Maintenance Scheduler → Disable**.
- **Manual Windows Commands (Admin CMD / PowerShell):**
  ```bat
  schtasks /Delete /TN "PCBoost_AutoStart" /F
  schtasks /Delete /TN "\PCBoost_WeeklyMaintenance" /F
  reg delete "HKCU\Software\Microsoft\Windows\CurrentVersion\Run" /v "PCBoost" /f
  ```

### 3. Complete Safe Uninstall (4 Steps)
1. Revert any active Boost Profile or Focus Lock.
2. Open **Snapshot & Undo** → click **Undo All** to restore all modified Windows settings to their original values.
3. Run the built-in uninstall helper to cleanly remove scheduled tasks, registry Run entries, and the Desktop shortcut:
   ```bat
   .\Start_PC_Boost.bat --uninstall
   ```
4. Right-click the System Tray icon → **Exit**, then delete the `PC_Boost` folder.

---

## 🇸🇦 الدليل السريع بالعربية

- **تشغيل مرة واحدة بضغطة زر بدون تثبيت بايثون (بايثون 3.12 مدمج وموقّع رسمياً داخل `python\` بدون أي ملف `.exe` غير موقّع):** فك الضغط ثم انقر مرتين على **`Start_PC_Boost.bat`** مرة واحدة فقط ووافق على صلاحية المسؤول (UAC) في تلك المرة؛ سيسجّل التطبيق مهمة الإقلاع الرسمية `PCBoost_AutoStart` بصلاحية عالية ليعمل تلقائياً مع كل تشغيل للكمبيوتر في شريط المهام بجانب الساعة **بدون تكرار رسائل UAC**.
- **تحديث تلقائي من GitHub عند الإقلاع فقط:** يفحص المستودع `mustafaalhaj/PC_Boost` مرة واحدة فقط بعد ~15 ثانية من إقلاع Windows عبر `version.json` و`ETag`، يفحص سلامة كود بايثون بـ `compile()` قبل التطبيق، يحفظ نسخة رجوع تلقائي في `data/_update_prev/`، ولا يمس مجلد `data/` أو إعداداتك أبداً.
- **الإيقاف والإلغاء الكامل متى شئت:**
  1. من **النسخ والتراجع ← تراجع عن الكل** لاستعادة إعدادات Windows الأصلية.
  2. من **الإعدادات** أطفئ **تشغيل تلقائي مع إقلاع Windows** (أو شغّل `.\Start_PC_Boost.bat --uninstall`).
  3. كليك يمين على الأيقونة بجانب الساعة ← **خروج نهائي**، ثم احذف المجلد بأمان.
- لفتح الدليل التفاعلي الكامل بالعربية والإنجليزية والفرنسية في المتصفح: **[`دليل PC Boost.html`](دليل%20PC%20Boost.html)** أو **[`PCBoost_Guide.html`](PCBoost_Guide.html)**.
