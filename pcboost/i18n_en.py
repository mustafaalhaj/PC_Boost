"""Complete English translation table for PC Boost UI, tweaks, modes, cleaner, debloater, errors, and logs."""
from __future__ import annotations

import re

EXACT: dict[str, str] = {
    # ---- Common buttons & chrome ----
    "جاهز": "Ready",
    "النظام جاهز": "SYSTEM READY",
    "الدليل": "Guide",
    "📖 الدليل": "📖 Guide",
    "🔄 تحديث": "🔄 Refresh",
    "🔍 فحص": "🔍 Scan",
    "تحليل النظام": "Analyze System",
    "🔍 تحليل النظام": "🔍 Analyze System",
    "تحرير الذاكرة (RAM)": "Clean RAM",
    "🧠 تحرير الذاكرة (RAM)": "🧠 Clean RAM",
    "🧠 تحرير RAM": "🧠 Clean RAM",
    "تسريع سريع": "Quick Boost",
    "⚡ تسريع سريع": "⚡ Quick Boost",
    "✖ إغلاق المحدد": "✖ End Selected",
    "إيقاف Gradle": "Stop Gradle",
    "تشغيل OneDrive": "Start OneDrive",
    "⏸ إيقاف OneDrive مؤقتاً": "⏸ Pause OneDrive",
    "إغلاق المجموعة": "End Group",
    "⛔ تعطيل المحدد": "⛔ Disable Selected",
    "✔ تفعيل المحدد": "✔ Enable Selected",
    "🧹 تنظيف المحدد": "🧹 Clean Selected",
    "تطبيق المحدد": "Apply Selected",
    "✔ تطبيق المحدد": "✔ Apply Selected",
    "تراجع عن المحدد": "Undo Selected",
    "↩ تراجع عن المحدد": "↩ Undo Selected",
    "تحديد المستحسن": "Select Recommended",
    "تحديد الاحترافي": "Select Pro",
    "🔥 تحديد الاحترافي": "🔥 Select Pro",
    "المطوّر والهوية (Developer)": "Developer & Identity",
    "إلغاء التحديد": "Clear Selection",
    "إنشاء نقطة استعادة قبل التطبيق": "Create Restore Point before applying",
    "تراجع": "Undo",
    " مستحسن ": " Recommended ",
    "مسؤول": "Admin",
    "  مسؤول": "  Admin",
    "💾 إنشاء نقطة استعادة": "💾 Create Restore Point",
    "تفعيل حماية النظام": "Enable System Protection",
    "فتح استعادة النظام": "Open System Restore",
    "📤 تصدير الإعدادات": "📤 Export Profile",
    "📥 استيراد إعدادات": "📥 Import Profile",
    "📂 مجلد النسخ": "📂 Backups Folder",
    "📄 ملف السجل": "📄 Log File",
    "↩ تراجع عن الكل": "↩ Undo All",
    "▶ تفعيل الوضع": "▶ Activate Mode",
    "↩ إلغاء الوضع واستعادة الحالة": "↩ Revert Mode & Restore",
    "📂 اختر مجلداً...": "📂 Choose Folder...",
    "🖥 سطح المكتب": "🖥 Desktop",
    "⏹ إيقاف الفحص": "⏹ Stop Scan",
    "⬆ المجلد الأعلى": "⬆ Parent Folder",
    "📂 فتح في مستكشف الملفات": "📂 Open in Explorer",
    "🔍 فحص المجلد المحدد": "🔍 Scan Selected Folder",
    "📂 إظهار في مستكشف الملفات": "📂 Show in Explorer",
    "🗑 نقل إلى سلة المحذوفات": "🗑 Move to Recycle Bin",
    "🔄 تحديث القائمة": "🔄 Refresh List",
    "🗑 إزالة المحدد": "🗑 Remove Selected",
    "↩ استعادة / تثبيت المحدد": "↩ Restore / Reinstall",
    "عرض المثبتة فقط": "Installed only",
    "📶 اختبار أسرع DNS": "📶 Benchmark DNS",
    "مسح كاش DNS": "Flush DNS Cache",
    "تحسين TCP/IP": "Optimize TCP/IP",
    "إعادة ضبط الشبكة (Winsock/IP)": "Reset Network (Winsock/IP)",
    "🔄 فحص صحة الأقراص": "🔄 Check Disk Health",
    "⚡ تشغيل TRIM لكل أقراص SSD": "⚡ Run SSD TRIM All",
    "1) فحص سريع (DISM CheckHealth)": "1) Quick Check (DISM CheckHealth)",
    "2) إصلاح صورة النظام (DISM RestoreHealth)": "2) Repair Image (DISM RestoreHealth)",
    "3) فحص وإصلاح الملفات (SFC /scannow)": "3) Scan & Repair Files (SFC /scannow)",
    "تنظيف WinSxS": "WinSxS Cleanup",
    "🔄 تحديث الاتصالات": "🔄 Refresh Connections",
    "🚫 حظر بالإنترنت (Firewall)": "🚫 Block in Firewall",
    "✖ إغلاق العملية": "✖ Kill Process",
    "🔄 تحديث القواعد": "🔄 Refresh Rules",
    "✔ رفع الحظر عن المحدد": "✔ Unblock Selected",
    "🔍 فحص التحديثات": "🔍 Check for Updates",
    "⬇ تحديث المحدد": "⬇ Update Selected",
    "⚡ تحديث الكل": "⚡ Update All",
    "🔄 تحديث القراءات": "🔄 Refresh Sensors",
    "🔋 إنشاء تقرير البطارية (HTML)": "🔋 Battery Report (HTML)",
    "حفظ الألعاب المخصصة": "Save Custom Games",
    "✔ تطبيق المظهر واللغة": "✔ Apply Theme & Language",
    "🌙 داكن (Dark)": "🌙 Dark",
    "☀ فاتح (Light)": "☀ Light",
    "المظهر:": "Theme:",
    "اللغة:": "Language:",
    "   |   اللغة:": "   |   Language:",

    # ---- Page headers & subtitles ----
    "لوحة التحليل": "Dashboard",
    "مراقبة حية للأداء مع رسوم بيانية وتوصيات مبنية على تحليل جهازك.":
        "Live performance monitoring with real-time charts and tailored system recommendations.",
    "الأوضاع السريعة (بضغطة زر)": "One-Click Quick Modes",
    "أوضاع جاهزة تجمع أفضل الإجراءات لحالتك الحالية مع زر «إلغاء الوضع» لإرجاع كل شيء كما كان.":
        "Pre-built optimization profiles with one-click Revert to restore your exact previous state.",
    "العمليات الجارية": "Running Processes",
    "البرامج التي تعمل الآن مرتبة حسب استهلاك الذاكرة. العمليات الأساسية للنظام والحماية محمية ولا يمكن إغلاقها من هنا.":
        "Running programs sorted by RAM usage. Essential Windows and antivirus processes are protected.",
    "برامج بدء التشغيل": "Startup Programs",
    "التعطيل هنا يعمل بنفس طريقة مدير المهام: لا يحذف البرنامج ولا الإدخال، ويمكن إعادة التفعيل في أي وقت.":
        "Disabling uses Windows Task Manager's StartupApproved flag — entries are never deleted and can be re-enabled anytime.",
    "تنظيف الملفات غير الضرورية": "Junk & Cache Cleaner",
    "يحذف محتوى مجلدات الكاش والملفات المؤقتة فقط. الملفات المستخدمة حالياً يتم تخطيها، ولا يتم المساس بملفاتك الشخصية.":
        "Cleans only temp and cache folders. In-use files are safely skipped and personal files are never touched.",
    "محلل المساحة والملفات الضخمة": "Disk Space Analyzer",
    "اكتشف بسرعة ما يستهلك المساحة على أي قرص (خصوصاً الأقراص الممتلئة مثل E:\\). الحذف ينقل إلى سلة المحذوفات فقط ومجلدات النظام محمية.":
        "Quickly find what uses space on any drive. Deletions move safely to the Recycle Bin and system folders are protected.",
    "تويكات الأداء": "Performance Tweaks",
    "تعديلات تسرّع الواجهة والاستجابة. كل تعديل يُحفظ قبله نسخة احتياطية ويمكن التراجع عنه.":
        "Tweaks to boost responsiveness, storage, CPU and gaming. Every change is backed up and reversible.",
    "الخصوصية وإيقاف التتبع": "Privacy & Scheduled Tasks",
    "تقليل البيانات التي يرسلها Windows وإيقاف الإعلانات والاقتراحات.":
        "Reduce Windows telemetry, disable ads/suggestions, and turn off background tracking tasks.",
    "الخدمات": "Windows Services",
    "تعطيل خدمات Windows غير الضرورية. التراجع يعيد نوع التشغيل الأصلي لكل خدمة.":
        "Disable non-essential Windows services. Undo restores each service's exact original startup type.",
    "إزالة التطبيقات غير المرغوبة (Debloater آمن)": "Safe App Debloater",
    "يعرض فقط التطبيقات الإضافية القابلة للإزالة بأمان (لا يمس المتجر أو الحماية أو التطبيقات الأساسية)، مع إمكانية الاستعادة في أي وقت.":
        "Lists only curated removable preinstalled apps (never Store, Defender, or core apps) with one-click Restore.",
    "صيانة النظام، صحة SSD، وتسريع الشبكة": "System Repair, SSD TRIM & Network DNS",
    "فحص وإصلاح ملفات Windows (SFC/DISM)، فحص صحة الأقراص وتشغيل TRIM للـ SSD، وتبديل DNS وتحسين الشبكة.":
        "Repair system files (SFC/DISM), check drive health, run SSD TRIM, benchmark & switch DNS, and optimize TCP.",
    "النسخ الاحتياطي والتراجع": "Backup, Undo & Profiles",
    "كل تعديل تطبقه الأداة يُسجَّل هنا مع قيمه الأصلية، وتُحفظ نسخة من مفاتيح الريجستري بصيغة ‎.reg‎ في مجلد data\\backups.":
        "Every applied tweak is logged here with its original values, alongside .reg registry backups in data\\backups.",
    "راقب سرعة التحميل والرفع لحظياً، واعرف أي برنامج متصل بالإنترنت الآن مع إمكانية إغلاقه أو حظره في الجدار الناري.":
        "Monitor real-time Download/Upload speeds, inspect active connections, and block programs in Windows Firewall.",
    "يعرض جميع البرامج التي لها إصدار أحدث على جهازك ويحدّثها بصمت وأمان عبر Windows Package Manager.":
        "Detects outdated software on your PC and upgrades selected or all apps silently via winget.",
    "حرارة واستهلاك بطاقة الرسوميات (GPU)، تفاصيل شرائح الذاكرة وسرعة XMP، اللوحة الأم، وتقرير صحة البطارية.":
        "Live GPU temperatures/load/VRAM, RAM DIMM slots & XMP status, CPU/Motherboard info, and Battery Health report.",
    "تحكّم في شريط المهام، التنظيف التلقائي للذاكرة، كاشف الألعاب التلقائي، المظهر (داكن/فاتح)، اللغة، وتحديثات GitHub.":
        "Configure System Tray, Auto RAM Cleaner, Auto Game Mode detector, Dark/Light theme, language, and GitHub updates.",

    # ---- Section headings & cards ----
    "الذاكرة (RAM)": "Memory (RAM)",
    "المعالج (CPU)": "Processor (CPU)",
    "نشاط القرص (Disk)": "Disk Activity",
    "الأقراص": "Drives",
    "التوصيات": "Recommendations",
    "أكثر البرامج استهلاكاً للذاكرة": "Top Memory Consumers",
    "اضغط «تحليل النظام» للحصول على توصيات.": "Click 'Analyze System' to generate recommendations.",
    "آمن — مستحسن لمعظم المستخدمين": "Safe — Recommended for most users",
    "متقدم — اقرأ التحذير قبل التطبيق": "Advanced — Read warning before applying",
    "احترافي 🔥 — أقصى أداء وزمن استجابة (قابل للتراجع)": "Pro / Extreme 🔥 — Maximum performance & low latency (reversible)",
    "التعديلات المطبقة بواسطة الأداة": "Tweaks Applied by PC Boost",
    "🌐 الشبكة وDNS": "🌐 Network & DNS",
    "بطاقة الشبكة:": "Network Adapter:",
    "💿 صحة الأقراص وتحسين SSD": "💿 Drive Health & SSD TRIM",
    "TRIM يحافظ على سرعة الكتابة في NVMe/SSD ولا يقوم بإلغاء تجزئة مضرة.":
        "TRIM keeps NVMe/SSD write speeds fast without harmful defragmentation.",
    "🩺 إصلاح وصيانة ملفات النظام (SFC & DISM)": "🩺 System File Repair (SFC & DISM)",
    "⬇ التحميل (Download)": "⬇ Download",
    "⬆ الرفع (Upload)": "⬆ Upload",
    "🎮 بطاقة الرسوميات (GPU)": "🎮 Graphics Card (GPU)",
    "🧩 المعالج واللوحة الأم": "🧩 CPU & Motherboard",
    "💾 شرائح الذاكرة (RAM & XMP)": "💾 RAM Modules & XMP",
    "🔋 البطارية": "🔋 Battery",
    "جهاز مكتبي — لا توجد بطارية متصلة.": "Desktop PC — No battery detected.",
    "🤖 الأتمتة الذكية وشريط المهام (System Tray)": "🤖 Smart Background Automation & System Tray",
    "تصغير الأداة إلى شريط المهام (System Tray) عند الضغط على ✕":
        "Minimize to System Tray when clicking close (✕)",
    "تفعيل تحرير الذاكرة (RAM) تلقائياً في الخلفية":
        "Enable automatic background RAM cleaning",
    "الحد الأدنى للتحرير التلقائي (%):": "Trigger threshold (%):",
    "كاشف الألعاب التلقائي (يفعّل وضع الألعاب فور فتح لعبة ويعيد الإعدادات عند إغلاقها)":
        "Auto Game Mode (activates Gaming Mode when a game launches and reverts when it closes)",
    "🎨 المظهر واللغة (Theme & Language)": "🎨 Appearance & Language",
    "☁ تحديثات GitHub": "☁ GitHub Updates",
    "اختر قرصاً أو مجلداً لبدء الفحص.": "Choose a drive or folder to start scanning.",

    # ---- Status values & Power plans ----
    "✔ مطبّق": "✔ Applied",
    "غير مطبّق": "Not applied",
    "غير متوفر": "Unavailable",
    "نظيف": "Clean",
    "مفعّل": "Enabled",
    "معطّل": "Disabled",
    "غير مفعّلة": "Not scheduled",
    "لم تعمل بعد": "Never run yet",
    "مثبت": "Installed",
    "غير مثبت": "Not installed",
    "آمن تماماً": "Safe",
    "بحذر": "Caution",
    "جيد": "Good",
    "قد يكون XMP غير مفعّل في BIOS": "XMP may be disabled in BIOS",
    "السرعة الأساسية (تحقق من XMP/EXPO)": "Base speed (check XMP/EXPO)",
    "تلقائي من الراوتر": "Automatic (DHCP)",
    "تلقائي (DHCP)": "Automatic (DHCP)",
    "يعمل على البطارية": "On Battery",
    "موصول بالشاحن": "Plugged In",
    "مشحونة بالكامل": "Fully Charged",
    "جاري الشحن": "Charging",
    "متصلة": "Connected",
    "متوازن": "Balanced",
    "أداء عالٍ": "High Performance",
    "الأداء العالي": "High Performance",
    "الأداء الفائق": "Ultimate Performance",
    "توفير الطاقة": "Power Saver",
    "ممتاز": "Excellent",
    "جيد جداً": "Very Good",
    "متوسط — يحتاج تحسين": "Fair — Needs Boost",
    "ضعيف — يحتاج تسريع": "Low — Boost Needed",
    "مساحة الأقراص": "Disk Space",
    "نظافة الملفات المؤقتة": "Temp / Cache Cleanliness",
    "بدء التشغيل والطاقة": "Startup & Power Plan",
    "التحسين واستقرار النظام": "Optimization & Uptime",

    # ---- Startup sources ----
    "المستخدم الحالي": "Current User",
    "كل المستخدمين": "All Users",
    "كل المستخدمين (32-bit)": "All Users (32-bit)",
    "مجلد بدء التشغيل": "Startup Folder",
    "مجلد بدء التشغيل (الكل)": "Startup Folder (All Users)",

    # ---- Focus priorities ----
    "منخفض جداً": "Idle / Very Low",
    "أقل من العادي": "Below Normal",
    "عادي": "Normal",
    "فوق العادي": "Above Normal",
    "عالي": "High",
    "عالي (موصى به)": "High (Recommended)",
    "الوقت الحقيقي": "Realtime",
    "الوقت الحقيقي (للمحترفين)": "Realtime (Pro)",

    # ---- Process groups & kinds ----
    "Java / Gradle / إضافات المحرر": "Java / Gradle / IDE Extensions",
    "إغلاقها يوقف ميزات Java في المحرر وبناء Gradle حتى تعيد فتحها.":
        "Closing stops IDE Java features and Gradle daemons until you reopen them.",
    "يوقف التحميلات الجارية.": "Stops active torrent downloads.",
    "يوقف المزامنة حتى تعيد تشغيل OneDrive أو تعيد تشغيل الجهاز.":
        "Pauses cloud sync until you start OneDrive again or reboot.",
    "يغلق Steam.": "Closes Steam client and helpers.",
    "تستخدمه برامج كثيرة لعرض واجهاتها؛ إغلاقه قد يغلق تلك الواجهات.":
        "Used by many apps for embedded UIs; closing may close those views.",
    "Android Studio / المحاكي": "Android Studio / Emulator",
    "احفظ عملك قبل الإغلاق.": "Save your work before closing.",
    "خادم Gradle (بناء مشاريع Android/Java)": "Gradle Daemon (Android/Java builds)",
    "خادم Kotlin": "Kotlin Daemon",
    "خادم لغة Java (إضافة المحرر)": "Java Language Server (IDE extension)",
    "Java من Android Studio": "Android Studio Java",

    # ---- DNS presets ----
    "Cloudflare (الأسرع والأكثر خصوصية)": "Cloudflare (Fastest & Private)",
    "Google DNS (سريع ومستقر)": "Google DNS (Fast & Reliable)",
    "Quad9 (حماية من المواقع الضارة)": "Quad9 (Malware Protection)",
    "AdGuard DNS (يحجب الإعلانات)": "AdGuard DNS (Ad Blocking)",
    "تلقائي من الراوتر (DHCP الافتراضي)": "Automatic from Router (Default DHCP)",

    # ---- Disk Analyzer categories ----
    "فيديو": "Video",
    "أرشيف ومضغوط": "Archives & Compressed",
    "برامج وأنظمة (ISO/EXE/APK)": "Apps & Images (ISO/EXE/APK)",
    "صور وتصميم": "Images & Design",
    "صوتيات": "Audio",
    "مستندات وكتب": "Documents & Books",
    "أخرى": "Other",
    "(ملفات مباشرة في المجلد)": "(Files directly in folder)",

    # ---- Modes ----
    "وضع الأداء الأقصى (الحزمة الآمنة)": "Max Performance Mode (Safe Pack)",
    "وضع التيربو الاحترافي 🔥 (Extreme Pro)": "Extreme Turbo Pro Mode 🔥",
    "وضع الألعاب": "Gaming Mode",
    "وضع النسخ السريع": "Fast Copy Mode",
    "مصمم خصيصاً لتسريع نسخ ونقل الملفات الكبيرة (خصوصاً إلى سطح المكتب).":
        "Designed to speed up large file transfers (especially to Desktop).",
    "وضع النسخ ونقل الملفات السريع (Fast Copy)": "Fast Copy Pro Mode",
    "مصمم خصيصاً لتسريع نسخ ونقل الملفات الضخمة والألعاب والمشاريع (خصوصاً إلى سطح المكتب).":
        "Engineered to maximize large file & game copy speeds (especially to Desktop/drives).",
    "حزمة الألعاب الاحترافية (Gaming Pro)": "Gaming Pro Low-Latency Pack",
    "يطلق قوة المعالج والكرت والشبكة بأقل زمن استجابة (Input Lag / Ping) ويوقف المشتتات.":
        "Unleashes CPU, GPU, Network & 0.5ms timer with minimum input lag and pauses background tasks.",
    "حزمة أقصى أداء للنظام (Max Everything)": "Ultra Max Everything Pack",
    "أقوى حزمة شاملة للنظام والعتاد والشبكة والتخزين في الأداة (بدون تثبيت خمول CPU أو ضوضاء مراوح).":
        "Strongest system-wide optimization pack (CPU/RAM/SSD/GPU/Net + 0.5ms timer, zero fan noise).",
    "الحزمة الآمنة الشاملة (Safe Pack)": "Safe Pack (Full Recommended)",
    "تطبّق كل التعديلات الآمنة المستحسنة (أداء + خصوصية + خدمات) بضغطة واحدة بدون أي مخاطرة.":
        "Applies all safe recommended performance, privacy & service tweaks in one click with zero risk.",
    "الحزمة المتوسطة الاحترافية (Balanced Pack)": "Balanced Pro Pack (Medium)",
    "مزيج قوي ومتوازن: كل الحزمة الآمنة + تحسينات SSD وGPU والشبكة بدون زيادة حرارة أو إيقاف حماية.":
        "Strong everyday balance: Safe Pack + SSD/GPU/Network optimizations without extra heat.",
    "وضع التيربو الاحترافي الخارق 🔥 (Extreme Turbo)": "Extreme Turbo Overclock 🔥 (Max + 100% Fans)",
    "الأقوى إطلاقاً: يفعل كل قوة الجهاز — جميع التويكات + كسر السرعة + قفل بوست الكرت + خيار المراوح 100%.":
        "Strongest overall: engages ALL Extreme tweaks + Overclock Engine + GPU boost clock lock + 100% Fan cooling.",
    "تفعيل خطة الطاقة «الأداء الفائق» وتسريع الواجهة والقوائم والإقلاع":
        "Activate High/Ultimate Power Plan, fast UI menus & zero startup delay",
    "تفعيل وضع الألعاب وإيقاف Game DVR ومنع الإعلانات والبحث الشبكي في ابدأ":
        "Enable Game Mode, disable Game DVR, ads & Start Menu Bing search",
    "تعطيل خدمات التتبع الآمنة غير الضرورية (DiagTrack، MapsBroker، Fax...)":
        "Disable safe non-essential telemetry services (DiagTrack, MapsBroker, Fax...)",
    "إيقاف خوادم Gradle الخاملة وتفريغ الذاكرة (RAM + Standby)":
        "Stop idle Gradle daemons and purge RAM + Standby memory",
    "آمنة 100% — وزر «إلغاء الوضع» يعيد كل شيء لحالته الأصلية":
        "100% safe — 'Revert' restores your exact original state",
    "كل تعديلات الحزمة الآمنة + تسريع NTFS/NVMe (LastAccess + 8.3 + memoryusage=2)":
        "All Safe Pack tweaks + NTFS/NVMe speed (LastAccess + 8.3 + memoryusage=2)",
    "تفعيل HAGS + DirectX Flip VRR + إيقاف MPO + أولوية MMCSS Pro":
        "Enable HAGS + DirectX Flip VRR + disable MPO + MMCSS Pro gaming priority",
    "منع تعليق USB وتوفير طاقة الشبكة ومنع عمل Chrome/Edge بالخلفية":
        "Disable USB Selective Suspend, NIC power saving & Chrome/Edge background",
    "تعطيل مهام التتبع المجدولة وإيقاف P2P لتحديثات Windows + تفريغ RAM":
        "Disable telemetry scheduled tasks, Windows Update P2P & flush RAM",
    "لا يرفع حرارة الخمول — مناسب للاستخدام اليومي الدائم مع تراجع كامل":
        "Zero idle heat increase — ideal for everyday use with full rollback",
    "إيقاف OneDrive مؤقتاً حتى لا يزاحم النسخ بالرفع السحابي":
        "Temporarily pause OneDrive so cloud uploads don't compete with file copies",
    "إغلاق برامج التورنت (uTorrent / qBittorrent) لتفريغ عرض نطاق القرص":
        "Close torrent clients (uTorrent / qBittorrent) to free disk bandwidth",
    "توسيع كاش NTFS ومنع خمول USB وإيقاف الفهرسة WSearch مؤقتاً (عند صلاحية المسؤول)":
        "Expand NTFS cache, disable USB suspend & pause WSearch indexing (Admin)",
    "تحرير الذاكرة (RAM + Standby) لتسريع التخزين المؤقت للنسخ":
        "Flush RAM & Standby memory to speed up file transfer caching",
    "زر «إلغاء الوضع» يعيد تشغيل OneDrive والفهرسة وكل الإعدادات تلقائياً":
        "'Revert' automatically restarts OneDrive, WSearch & restores all settings",
    "المعالج: خطة الأداء الفائق + Turbo Aggressive + EPP=0 + فك ركن الأنوية P+E":
        "CPU: Ultimate Power Plan + Turbo Aggressive + EPP=0 + Unpark P+E cores",
    "الرسوميات: GPU MSI High + HAGS + PCIe ASPM Off + MMCSS Max + إيقاف MPO":
        "Graphics: GPU MSI High + HAGS + PCIe ASPM Off + MMCSS Max + MPO Off",
    "التحكم والشبكة: ماوس Raw 1:1 + تعطيل Nagle + TCP Pro + إيقاف توفير طاقة NIC/USB":
        "Input & Net: Raw 1:1 mouse + Nagle Off + TCP Pro + NIC/USB power save Off",
    "النظام: مؤقت النواة الدقيق 0.5ms + إيقاف Game DVR + إيقاف OneDrive وGradle + تفريغ RAM":
        "System: 0.5ms Kernel Timer + Game DVR Off + pause OneDrive/Gradle + RAM flush",
    "زر «إلغاء الوضع» يعيد خطة الطاقة والمؤقت وOneDrive وكل الإعدادات":
        "'Revert' restores Power Plan, 0.5ms timer, OneDrive & all settings",
    "تدمج الحزمة الآمنة + المتوسطة + الألعاب + جميع تعديلات SSD وTCP Pro":
        "Combines Safe + Balanced + Gaming + all SSD & TCP Pro optimizations",
    "تحسين الذاكرة والنواة (NoPagingExecutive + IoPageLockLimit 128MB + NVMe NoIdle)":
        "Kernel & Memory: NoPagingExecutive + IoPageLockLimit 128MB + NVMe NoIdle",
    "استقرار تعريف الرسوميات (TdrDelay 10s + GPU MSI High + HAGS + ASPM Off)":
        "GPU stability: TdrDelay 10s + GPU MSI High + HAGS + ASPM Off",
    "تشغيل مؤقت النواة الدقيق 0.5ms + تفريغ RAM الكامل + إيقاف Gradle":
        "Engage 0.5ms Kernel Timer + full RAM flush + stop Gradle daemons",
    "نسخة احتياطية كاملة — وزر «إلغاء الوضع» يعيد الجهاز كما كان تماماً":
        "Full backup included — 'Revert' restores your PC to its exact prior state",
    "يشغّل جميع تعديلات الأداء القصوى (بما فيها منع خمول CPU C-States Off + IRQ8 + Disable Memory Compression)":
        "Enables maximum system tweaks (CPU C-States Off + IRQ8 + Memory Compression Off)",
    "يفعّل محرك كسر السرعة: Turbo Aggressive + قفل تردد بوست كرت NVIDIA + رفع حد الطاقة":
        "Engages OC engine: Turbo Aggressive + NVIDIA boost clock lock + power headroom",
    "تفعيل التبريد الأقصى (مراوح كرت الشاشة 100% + Active Cooling) للسيطرة الكاملة على الحرارة":
        "Engages Max Cooling (100% GPU fans + Active System Cooling) for peak thermals",
    "مؤقت النواة 0.5ms + إيقاف المشتتات (OneDrive / Torrent / Gradle) + تفريغ RAM":
        "0.5ms Kernel Timer + pause distractors (OneDrive / Torrent / Gradle) + RAM flush",
    "زر «إلغاء الوضع» يفك كسر السرعة ويعيد المراوح Auto والمؤقت وكل التعديلات فوراً":
        "'Revert' unlocks clocks, restores Auto fans, 0.5ms timer & all tweaks instantly",

    # ---- Cleaner targets ----
    "الملفات المؤقتة للمستخدم": "User Temp Files",
    "مجلد %TEMP% (الملفات الأقدم من يوم).": "%TEMP% folder (files older than 24h).",
    "ملفات Windows المؤقتة": "Windows Temp Files",
    r"C:\Windows\Temp (الأقدم من يوم).": r"C:\Windows\Temp (older than 24h).",
    "ملفات تحديثات Windows المحمّلة": "Windows Update Download Cache",
    "تحديثات مثبتة سابقاً، ويعيد Windows تحميل ما يحتاجه.": "Already-installed update files; Windows re-downloads if needed.",
    "ذاكرة تحسين التسليم (Delivery Optimization)": "Delivery Optimization Cache",
    "ملفات تحديثات تشاركها الأجهزة.": "Cached Windows Update delivery files.",
    "ذاكرة الصور المصغرة": "Thumbnail Cache",
    "يعيد Windows إنشاءها تلقائياً.": "Automatically rebuilt by Windows.",
    "ذاكرة الإنترنت المؤقتة (INetCache)": "Windows Internet Cache (INetCache)",
    "ملفات مؤقتة لمكونات الويب في Windows.": "Temporary web cache for Windows components.",
    "ذاكرة Microsoft Edge المؤقتة": "Microsoft Edge Cache",
    "لا يحذف كلمات المرور أو السجل أو الإشارات المرجعية.": "Never deletes passwords, history, or bookmarks.",
    "ذاكرة Google Chrome المؤقتة": "Google Chrome Cache",
    "ذاكرة الظلال (DirectX / NVIDIA / AMD)": "GPU Shader Cache (DirectX / NVIDIA / AMD)",
    "يعيد نظام الرسوميات بناءها عند الحاجة.": "Rebuilt automatically by your graphics driver when needed.",
    "ملفات الأعطال وتقارير الأخطاء": "Crash Dumps & Error Reports",
    "تقارير الأعطال القديمة (Crash Dumps / WER).": "Old Crash Dumps and Windows Error Reporting archives.",
    "سجلات Windows القديمة": "Old Windows CBS/DISM Logs",
    "سجلات CBS/DISM الأقدم من أسبوع.": "CBS/DISM log files older than 7 days.",
    "سجلات Gradle": "Gradle Daemon Logs",
    "ملفات سجل خوادم Gradle (لا يحذف ذاكرة المكتبات).": "Gradle daemon .out.log files (keeps dependency cache).",
    "سلة المحذوفات": "Recycle Bin",
    "يفرغ سلة المحذوفات على كل الأقراص نهائياً.": "Permanently empties the Recycle Bin on all drives.",

    # ---- Debloater apps (titles & descriptions) ----
    "أخبار Microsoft (Bing News)": "Microsoft News (Bing News)",
    "تطبيق الأخبار الافتراضي.": "Preinstalled Windows news app.",
    "الطقس (Bing Weather)": "Microsoft Weather (Bing Weather)",
    "تطبيق الطقس الافتراضي.": "Preinstalled Windows weather app.",
    "بحث Bing": "Bing Search",
    "مكون بحث Bing الإضافي.": "Additional Bing web search extension.",
    "محرر فيديو سحابي مثبت مسبقاً.": "Preinstalled cloud video editor.",
    "ألعاب Solitaire": "Microsoft Solitaire Collection",
    "مجموعة ألعاب الورق المثبتة مسبقاً.": "Preinstalled card games bundle.",
    "مركز الملاحظات (Feedback Hub)": "Windows Feedback Hub",
    "تطبيق إرسال الملاحظات لـ Microsoft.": "App for submitting feedback to Microsoft.",
    "الحصول على مساعدة (Get Help)": "Microsoft Get Help",
    "تطبيق الدعم التلقائي.": "Automated Microsoft support assistant.",
    "النصائح (Tips / Get Started)": "Windows Tips (Get Started)",
    "جولة تعليمية لنظام Windows.": "Introductory Windows walkthrough app.",
    "الخرائط (Maps)": "Windows Maps",
    "تطبيق خرائط Windows.": "Built-in Windows Maps application.",
    "الأشخاص (People)": "Microsoft People",
    "جهات الاتصال القديمة.": "Legacy Windows contacts app.",
    "أداة أتمتة مكتبية من Microsoft.": "Microsoft desktop workflow automation tool.",
    "المساعدة السريعة (Quick Assist)": "Microsoft Quick Assist",
    "أداة دعم عن بعد من Microsoft.": "Microsoft remote assistance utility.",
    "تطبيق Microsoft 365 (Office Hub)": "Microsoft 365 (Office Hub)",
    "اختصار ترويجي لحزمة Office السحابية.": "Promotional shortcut for cloud Office apps.",
    "المساعد الصوتي القديم.": "Legacy Cortana voice assistant.",
    "تطبيق قوائم المهام.": "Task & to-do list app.",
    "الأفلام والتلفاز": "Movies & TV",
    "مشغل الفيديو القديم.": "Legacy Windows video player.",
    "مشغل الوسائط (Groove / Media Player)": "Media Player (Groove / Windows Media)",
    "لا تزله إذا كنت تستخدم مشغل Windows الافتراضي.": "Keep it if you use the default Windows media player.",
    "رابط الهاتف (Phone Link)": "Phone Link",
    "يربط هاتف Android بالحاسوب؛ أزله إن لم تستخدمه.": "Links your Android/iPhone to PC; remove if unused.",
    "تطبيق Copilot": "Copilot App",
    "مساعد Microsoft الذكي المثبت كتطبيق.": "Standalone Microsoft Copilot AI assistant app.",
    "لوحة مطورين إضافية من Microsoft.": "Optional Microsoft developer dashboard.",
    "Outlook الجديد": "New Outlook for Windows",
    "عميل بريد الويب الجديد من Microsoft.": "Microsoft's web-based Outlook mail client.",
    "Microsoft Teams (النسخة المنزلية)": "Microsoft Teams (Personal)",
    "تطبيق المحادثة المدمج في Windows 11.": "Built-in Windows 11 personal chat client.",
    "تطبيق Xbox القديم": "Legacy Xbox Companion App",
    "أزله فقط إن لم تلعب ألعاب Xbox/Game Pass.": "Remove only if you don't play Xbox/Game Pass titles.",
    "تطبيق Xbox": "Xbox App (Game Pass)",
    "تطبيق Xbox Game Pass — لا تزله إذا كنت تستخدم Game Pass.": "Xbox Game Pass launcher — keep if you use Game Pass.",
    "شريط ألعاب Xbox (Game Bar)": "Xbox Game Bar",
    "لا تزله إذا كنت تستخدم اختصار Win+G.": "Keep it if you use the Win+G overlay shortcut.",
    "مسجل الصوت": "Sound Recorder",
    "تطبيق تسجيل الصوت الافتراضي.": "Built-in Windows audio recorder.",
    "الملاحظات الملصقة (Sticky Notes)": "Microsoft Sticky Notes",
    "تطبيق الملاحظات الصغيرة على سطح المكتب.": "Desktop sticky notes app.",

    # ---- Tweaks titles ----
    "خطة طاقة «الأداء الفائق»": "Ultimate / High Performance Power Plan",
    "المؤثرات البصرية: أفضل أداء": "Visual Effects: Best Performance",
    "إيقاف الشفافية": "Disable Transparency Effects",
    "تسريع ظهور القوائم": "Faster Menu Show Delay (50ms)",
    "إلغاء تأخير برامج بدء التشغيل": "Remove Startup Apps Delay",
    "تفعيل وضع الألعاب": "Enable Windows Game Mode",
    "إيقاف التسجيل الخلفي للألعاب (Game DVR)": "Disable Game DVR Background Recording",
    "قائمة النقر الأيمن الكلاسيكية (Windows 11)": "Windows 11 Classic Context Menu",
    "تسريع إيقاف التشغيل": "Faster App Shutdown Timeout",
    "تحسين SSD/NTFS: إيقاف تحديث وقت آخر وصول": "SSD/NTFS: Disable Last Access Timestamps",
    "تحسين NTFS: إيقاف أسماء الملفات القصيرة (8.3)": "NTFS: Disable 8.3 Short File Names",
    "تقليل زمن استجابة الشبكة للألعاب (تعطيل Nagle)": "Lower Gaming Network Latency (Disable Nagle)",
    "منع تطبيقات المتجر من العمل في الخلفية": "Disable Store Background Apps",
    "جدولة معالج الرسوميات بالعتاد (HAGS)": "Hardware-Accelerated GPU Scheduling (HAGS)",
    "تحسين استجابة النظام والشبكة": "Multimedia System & Network Responsiveness",
    "إيقاف السبات (Hibernate)": "Disable Hibernation (Free hiberfil.sys)",
    "إلغاء إيقاف أنوية المعالج (CPU Core Unparking)": "CPU Core Unparking (100% Active Cores)",
    "إيقاف خنق طاقة المعالج للتطبيقات (Disable Power Throttling)": "Disable CPU Power Throttling",
    "أولوية قصوى لاستجابة البرامج والألعاب (Win32Priority 0x26)": "Foreground Responsiveness (Win32Priority 0x26)",
    "أولوية GPU والمعالج والقرص للألعاب (MMCSS Pro)": "MMCSS Pro Gaming GPU/CPU/IO Priority",
    "تفعيل MSI Mode لبطاقة الرسوميات (خفض DPC Latency)": "Enable GPU MSI Mode (Lower DPC Latency)",
    "إيقاف Multi-Plane Overlay (MPO) لمنع التقطيع والوميض": "Disable Multi-Plane Overlay (MPO)",
    "تحسين عرض الألعاب (DirectX Flip Model + VRR)": "DirectX Windowed Games Optimization + VRR",
    "إيقاف تسارع الماوس (Raw 1:1 Precision)": "Disable Mouse Acceleration (Raw 1:1 Aim)",
    "توسيع ذاكرة نظام الملفات NTFS (تسريع نسخ آلاف الملفات)": "Expand NTFS Memory Cache (memoryusage=2)",
    "إبقاء نواة النظام والتعريفات في الذاكرة (DisablePagingExecutive)": "Keep Kernel & Drivers in RAM (DisablePagingExecutive)",
    "إيقاف تعليق منافذ USB (سرعة مستقرة للفلاشات والماوس)": "Disable USB Selective Suspend",
    "إيقاف توفير الطاقة لبطاقة الشبكة (ثبات Ping ومنع التقطع)": "Disable Network Adapter Power Saving",
    "منع Chrome وEdge من العمل في الخلفية بعد الإغلاق": "Stop Chrome & Edge Background / Startup Boost",
    "إيقاف رفع تحديثات Windows لأجهزة أخرى (P2P Off)": "Disable Windows Update P2P Sharing",
    "إيقاف ضغط الذاكرة (Disable Memory Compression)": "Disable Memory Compression",
    "إيقاف عزل النواة للألعاب (Memory Integrity / HVCI Off)": "Disable Core Isolation / HVCI for Gaming",
    "إطلاق استجابة المعالج القصوى (EPP 0 + Turbo 100% + P/E)": "Max CPU Responsiveness (EPP 0 + Turbo 100% + P/E Cores)",
    "تثبيت تردد المعالج ومنع الخمول (Disable C-States Idle)": "Lock CPU Clocks & Disable Idle (C-States Off)",
    "إلغاء توفير طاقة PCIe لكرت الشاشة وSSD (ASPM Off)": "Disable PCIe Link State Power Saving (ASPM Off)",
    "أولوية عالية لمقاطعات كرت الشاشة (GPU MSI High Priority)": "GPU MSI High Interrupt Priority",
    "تخصيص جدولة المعالج الكاملة للألعاب (SystemResponsiveness 0)": "Full Scheduler Priority for Games (SystemResponsiveness 0)",
    "رفع حد قفل صفحات الذاكرة للإدخال/الإخراج (IoPageLockLimit)": "Raise RAM I/O Page Lock Limit (128 MB)",
    "تفعيل التيربو الهجومي والتبريد النشط للمعالج (Aggressive + Active Cooling)":
        "CPU Aggressive Turbo Boost + Active Fan Cooling Policy",
    "منع خمول أقراص NVMe وSSD (Disk Idle Off)": "Disable NVMe / SSD Idle Sleep",
    "إيقاف Prefetch/Superfetch لأقراص NVMe/SSD": "Disable Prefetch / Superfetch for NVMe/SSD",
    "تسريع بروتوكول TCP/IP والمنافذ للألعاب والتحميل (TCP Pro)":
        "TCP/IP Pro Optimization (Tcp1323 + SACK + MaxUserPort)",
    "رفع أولوية مؤقت النظام الحقيقي (IRQ8 Priority)": "High Real-Time System Timer IRQ8 Priority",
    "زيادة مهلة استقرار تعريف كرت الشاشة (TdrDelay 10s)": "GPU Stability Buffer (TdrDelay 10s)",
    "أقصى تثبيت وصعود للتيربو على المعالج (IdealAggressive + Turbo Hold)":
        "CPU IdealAggressive Turbo Hold & Peak Clock Ramp (PERFINCPOL=3 + Unpark P/E)",
    "إيقاف معرّف الإعلانات": "Disable Advertising ID",
    "إيقاف التجارب المخصصة": "Disable Tailored Experiences",
    "إيقاف الاقتراحات والإعلانات في Windows": "Disable Windows Suggestions & Ads",
    "إيقاف بحث Bing في قائمة ابدأ": "Disable Bing Web Search in Start Menu",
    "إيقاف طلبات التقييم والملاحظات": "Disable Windows Feedback Prompts",
    "إيقاف جمع بيانات الكتابة والحبر": "Disable Typing & Inking Telemetry",
    "تقليل بيانات التشخيص (Telemetry) للحد الأدنى": "Minimize Diagnostic Telemetry",
    "إيقاف سجل النشاط": "Disable Activity History",
    "إيقاف الأدوات (Widgets) والأخبار": "Disable Widgets & News Panel",
    "إيقاف Copilot وRecall": "Disable Copilot & Recall Policies",
    "إيقاف تقارير الأخطاء لـ Microsoft": "Disable Windows Error Reporting",
    "تعطيل مهام الجدولة الخاصة بالتتبع (Scheduled Tasks)": "Disable Telemetry Scheduled Tasks",
    "تعطيل مهام الملاحظات والخرائط المجدولة": "Disable Feedback & Maps Scheduled Tasks",
    "خدمة التتبع والقياس (DiagTrack)": "Telemetry Service (DiagTrack)",
    "خدمة توجيه رسائل WAP (dmwappushservice)": "WAP Push Telemetry Service (dmwappushservice)",
    "مدير الخرائط المحملة (MapsBroker)": "Downloaded Maps Manager (MapsBroker)",
    "خدمة العرض التجريبي للمتاجر (RetailDemo)": "Retail Demo Service (RetailDemo)",
    "خدمة الفاكس (Fax)": "Fax Service",
    "خدمة SysMain (Superfetch)": "SysMain (Superfetch) Service",
    "خدمة الفهرسة (Windows Search)": "Windows Search Indexing (WSearch)",
    "خدمة الطباعة (Print Spooler)": "Print Spooler Service",
    "خدمات Xbox": "Xbox Services",
    "خدمة تحديد الموقع (lfsvc)": "Geolocation Service (lfsvc)",

    # ---- Tweaks descriptions & warnings (ALL 54 tweaks) ----
    "يتطلب إعادة تشغيل مستكشف الملفات": "Explorer restart needed",
    "يتطلب تسجيل الخروج": "Sign-out required",
    "يتطلب إعادة تشغيل الجهاز": "Reboot required",
    "تفعيل خطة Ultimate/High Performance بدل «متوازن»، فيعمل المعالج بسرعته الكاملة. مناسب للحاسوب المكتبي.":
        "Enables Ultimate/High Performance power plan instead of Balanced so the CPU runs at peak responsiveness.",
    "إيقاف الحركات والظلال والتأثيرات مع إبقاء تنعيم الخطوط. يخفف الحمل على الواجهة.":
        "Disables window animations and shadows while keeping font smoothing enabled for snappier UI performance.",
    "إيقاف تأثير الشفافية في شريط المهام وقائمة ابدأ.":
        "Disables Acrylic/Mica transparency effects in the Taskbar and Start Menu to reduce DWM GPU overhead.",
    "تقليل تأخير القوائم الفرعية من 400 إلى 50 ملي ثانية.":
        "Reduces submenu popup delay from 400ms down to 50ms for instant navigation.",
    "يجعل Windows يشغّل برامج بدء التشغيل فوراً بدل الانتظار بعد الدخول.":
        "Eliminates the built-in Windows logon startup delay so startup apps launch immediately.",
    "يعطي الأولوية للعبة أو البرنامج الذي يعمل في الواجهة.":
        "Prioritizes foreground games and active applications while reducing background interruptions.",
    "يوقف تسجيل الفيديو في الخلفية الذي يستهلك المعالج والقرص أثناء اللعب.":
        "Disables background Game DVR clip recording that consumes CPU, GPU, and disk I/O during gameplay.",
    "يُظهر القائمة الكاملة مباشرة بدون «إظهار المزيد من الخيارات» وبأداء أسرع في مستكشف الملفات.":
        "Restores the full classic Windows 11 right-click menu immediately without 'Show more options'.",
    "يقلل وقت انتظار البرامج المعلّقة عند إغلاق الجهاز إلى ثانيتين.":
        "Reduces shutdown wait timeout for unresponsive apps to 2 seconds for faster reboots.",
    "يمنع نظام الملفات من الكتابة على القرص في كل مرة تقرأ فيها ملفاً؛ يسرّع القراءة والنسخ ويطيل عمر SSD.":
        "Stops NTFS from writing last-access timestamps on every file read — speeds up I/O and extends SSD lifespan.",
    "يسرّع إنشاء ونسخ المجلدات التي تحتوي على آلاف الملفات الصغيرة (مثل مشاريع البرمجة).":
        "Speeds up creating and copying folders with thousands of small files (such as code repositories).",
    "يؤثر فقط على البرامج القديمة جداً من عصر DOS (16-bit).":
        "Only affects legacy 16-bit DOS-era applications.",
    "يفعّل TcpAckFrequency وTCPNoDelay على بطاقة الشبكة النشطة لتقليل التأخير (Ping/Latency) في الألعاب الأونلاين.":
        "Enables TcpAckFrequency and TCPNoDelay on active network adapters to lower online gaming ping/latency.",
    "مخصص لتقليل التأخير؛ قد يقلل قليلاً من كفاءة نقل الملفات الضخمة عبر الشبكة المحلية.":
        "Optimized for low latency; may slightly reduce bulk LAN file transfer efficiency.",
    "يمنع تطبيقات Microsoft Store من العمل وهي مغلقة، فيوفر الذاكرة والمعالج.":
        "Prevents Microsoft Store apps from running in the background while closed, saving RAM and CPU.",
    "قد تتوقف إشعارات بعض التطبيقات مثل WhatsApp وPhone Link وهي مغلقة.":
        "Notifications from some Store apps (like WhatsApp or Phone Link) may pause while closed.",
    "يقلل التأخير في الألعاب مع بطاقات NVIDIA/AMD الحديثة.":
        "Reduces gaming latency and improves frame pacing on modern NVIDIA/AMD GPUs.",
    "إذا ظهر تقطيع في الألعاب أو البث فتراجع عنه.":
        "If you notice stuttering in games or streaming software, simply undo it.",
    "يقلل نسبة المعالج المحجوزة للخلفية ويلغي تقييد الشبكة أثناء تشغيل الوسائط.":
        "Lowers CPU reserved for background tasks and removes network throttling during media playback.",
    "يحذف ملف hiberfil.sys فيحرر عدة غيغابايت من القرص C:.":
        "Deletes hiberfil.sys to reclaim several gigabytes of free space on drive C:.",
    "يلغي خياري «السبات» و«بدء التشغيل السريع».":
        "Disables both Hibernate and Windows Fast Startup.",
    "يبقي جميع أنوية المعالج (i5-13400F P+E) نشطة بنسبة 100% بدون نوم مفاجئ؛ يمنع التقطيع اللحظي في الألعاب والبناء.":
        "Keeps all CPU cores (P+E) 100% unparked to prevent micro-stutters during gaming and builds.",
    "يمنع Windows 11 من خفض تردد البرامج في الخلفية والواجهة — ممتاز للحاسوب المكتبي والبرمجة والنسخ والألعاب.":
        "Stops Windows 11 from throttling CPU frequency for apps — ideal for desktops, dev work, transfers, and gaming.",
    "يضبط جدولة المعالج على «استجابة قصيرة ومتغيرة بأولوية عالية للنافذة النشطة» لتقليل التأخير (Input Lag).":
        "Sets CPU scheduler to short, variable quanta with high foreground boost to minimize input lag.",
    "يرفع أولوية بطاقة الرسوميات (GPU Priority=8) والجدولة (High) والقرص (SFIO High) تلقائياً عند تشغيل الألعاب.":
        "Automatically raises GPU Priority (8), High scheduling, and High SFIO disk priority for games.",
    "يحوّل مقاطعات بطاقة الرسوميات إلى Message Signaled Interrupts لتقليل زمن الاستجابة والتقطيع.":
        "Switches GPU interrupts to Message Signaled Interrupts (MSI) to reduce DPC latency and stutter.",
    "معظم البطاقات الحديثة تدعمه؛ إذا واجهت أي مشكلة في العرض فتراجع عنه.":
        "Supported by most modern GPUs; undo if you experience any display issues.",
    "حل معروف وموصى به من NVIDIA/AMD لمشاكل التقطيع والوميض الأسود وبطء Alt-Tab في Windows 11.":
        "Well-known NVIDIA/AMD workaround for stuttering, black flashes, and slow Alt-Tab on Windows 11.",
    "يفعّل SwapEffectUpgradeEnable وVRR لتقليل تأخير الإطارات في ألعاب Windowed وBorderless.":
        "Enables SwapEffectUpgradeEnable and VRR optimizations to reduce frame latency in windowed/borderless games.",
    "يجعل حركة المؤشر دقيقة بنسبة 1:1 بدون تسارع Windows — أساسي لألعاب التصويب (FPS).":
        "Delivers true 1:1 raw cursor precision without Windows pointer acceleration — essential for FPS games.",
    "يرفع ذاكرة الكاش الداخلية لنظام الملفات (fsutil memoryusage=2) لتسريع النسخ والفهرسة والمشاريع الضخمة.":
        "Expands the NTFS file system cache (memoryusage=2) to speed up large copies, indexing, and big projects.",
    "يمنع Windows من تفريغ ملفات النواة والتعريفات إلى القرص الصلب، فيرفع سرعة الاستجابة مع 16 GB RAM.":
        "Keeps Windows kernel code and drivers resident in physical RAM instead of paging to disk (best with 16 GB+ RAM).",
    "يمنع Windows من تقليل طاقة منافذ USB أثناء نسخ الملفات من فلاشة أو استخدام الماوس والسماعة.":
        "Prevents Windows from powering down USB ports during drive transfers or while using mice and headsets.",
    "يمنع Windows من إطفاء أو تخفيض طاقة بطاقة Ethernet/Wi-Fi أثناء اللعب أو التحميل.":
        "Prevents Windows from putting your Ethernet/Wi-Fi adapter into power-saving sleep during gaming or downloads.",
    "يوقف Edge Startup Boost وعمليات Chrome الخلفية التي تستهلك RAM وCPU حتى بعد إغلاق المتصفح.":
        "Disables Edge Startup Boost and Chrome/Edge background processes that consume RAM and CPU after closing.",
    "يمنع Delivery Optimization من استهلاك سرعة الرفع والقرص لمشاركة تحديثات Windows عبر الشبكة.":
        "Stops Windows Delivery Optimization from using your upload bandwidth and disk to share updates via P2P.",
    "يلغي عملية Memory Compression التي تستهلك المعالج؛ مفيد لتقليل التأخير عند توفر ذاكرة كافية.":
        "Disables Windows Memory Compression to save CPU cycles and reduce latency when you have ample RAM.",
    "مفيد إذا كانت الذاكرة المتاحة كافية؛ إذا كانت ذاكرتك تمتلئ دائماً 95%+ فأبقِ الضغط مفعلاً.":
        "Recommended when you have enough RAM; keep Memory Compression enabled if RAM often exceeds 95%.",
    "يرفع أداء الألعاب المعتمدة على المعالج بنسبة 5%–15% على Windows 11 (معروف رسمياً من Microsoft).":
        "Boosts CPU-bound gaming performance by 5%–15% on Windows 11 (officially documented by Microsoft).",
    "أمني: يوقف طبقة عزل النواة (HVCI) لصالح الأداء؛ يمكنك إعادته في أي وقت بضغطة تراجع.":
        "Security note: disables Memory Integrity (HVCI) for gaming performance; fully reversible with one click.",
    "يضبط سياسة كفاءة الطاقة على 0 (أقصى تردد واستجابة لأنوية الأداء والكفاءة) ويثبّت حد التيربو عند 100%.":
        "Sets Energy Performance Preference (EPP) to 0 for P+E cores and locks Turbo Boost policy at 100%.",
    "يمنع المعالج من الدخول في حالات السكون اللحظي (C-States) لتثبيت التردد ومنع التقطيع الجزئي في الألعاب التنافسية.":
        "Disables CPU idle C-States to lock peak clocks and eliminate micro-stutters in competitive games.",
    "يرفع حرارة المعالج واستهلاك الطاقة أثناء الخمول لأنه يبقي الأنوية مستيقظة دائماً.":
        "Increases idle CPU temperatures and power draw since cores remain active continuously.",
    "يبقي مسار PCI Express على الطاقة الكاملة لمنع أي تأخير إيقاظ على كرت الشاشة وأقراص NVMe.":
        "Keeps PCI Express links at full power to eliminate wake-up latency on GPUs and NVMe drives.",
    "يضبط DevicePriority = High لمقاطعات كرت الشاشة لتقليل تأخير الإطارات وزمن استجابة التعريف.":
        "Sets DevicePriority = High on GPU interrupt delivery to reduce frame latency and driver overhead.",
    "يخفض الحصة المحجوزة للخلفية إلى 0% ويفعّل AlwaysOn للألعاب لتقليل زمن الاستجابة.":
        "Reduces reserved background CPU share to 0% and enables AlwaysOn scheduling for games.",
    "يوسّع ذاكرة قفل صفحات I/O إلى 128 MB لتسريع التدفق بين الرامات والقرص والعتاد على الأجهزة ذات 16 GB+.":
        "Expands the I/O page lock buffer to 128 MB for faster RAM/disk/hardware throughput on 16 GB+ PCs.",
    "يضبط PERFBOOSTMODE=Aggressive ويضع سياسة التبريد على Active لدفع المراوح قبل خفض تردد المعالج.":
        "Sets PERFBOOSTMODE=Aggressive and Active Cooling Policy so fans ramp up before the CPU throttles.",
    "يمنع Windows من إطفاء القرص أو إدخال NVMe في وضع السكون لتفادي تأخير القراءة والكتابة المفاجئ.":
        "Prevents Windows from putting NVMe/SSD drives to sleep to avoid sudden read/write wake stalls.",
    "يقلل كتابة ملفات التمهيد غير الضرورية على أقراص SSD السريعة ويحرر جزءاً من الذاكرة والقرص.":
        "Reduces unnecessary prefetch writes on fast NVMe/SSD drives and frees memory and disk I/O.",
    "مفيد لأقراص SSD/NVMe؛ لا يُنصح بإيقافه إذا كان النظام يعمل من قرص HDD ميكانيكي بطيء.":
        "Great for SSD/NVMe drives; not recommended if Windows boots from a mechanical HDD.",
    "يفعّل Windows Scaling (Tcp1323Opts) وSACK ويرفع MaxUserPort ويقلل TimeWaitDelay لتدفق أسرع وثبات Ping.":
        "Enables TCP Window Scaling (Tcp1323Opts) & SACK, raises MaxUserPort, and lowers TimeWaitDelay for stable ping.",
    "يعطي أولوية فورية لمؤقت الساعات في النظام لتقليل التذبذب (Frametime Jitter) في الألعاب.":
        "Gives real-time CMOS/RTC clock timer (IRQ8) priority to reduce frametime jitter in games.",
    "يرفع مهلة TDR إلى 10 ثوانٍ لمنع إعادة تشغيل التعريف المفاجئة تحت أحمال الكسر الثقيلة.":
        "Raises GPU driver TDR timeout to 10 seconds to prevent false driver resets under heavy boost loads.",
    "يدفع صعود التيربو فوراً للمستوى الأعلى (PERFINCPOL=3 IdealAggressive)، ويمنع الهبوط المفاجئ (PERFDECPOL=0)، ويفعّل حساسية زمن الاستجابة 100% وفك الأنوية P+E بالكامل (مهم جداً للمعالجات المقفولة مثل i5-13400F).":
        "Drives instant Turbo ramp (PERFINCPOL=3 IdealAggressive), prevents sudden downclocking (PERFDECPOL=0), and unparks all P+E cores (especially effective on locked CPUs).",
    "يمنع التطبيقات من استخدام معرّف إعلاني لتتبعك.":
        "Prevents apps from using your Windows advertising ID for cross-app ad tracking.",
    "يمنع Microsoft من استخدام بيانات التشخيص لعرض نصائح وإعلانات مخصصة.":
        "Stops Microsoft from using diagnostic data to display personalized tips and ads.",
    "يوقف الإعلانات في قائمة ابدأ والإعدادات وشاشة القفل، والتثبيت التلقائي للتطبيقات المقترحة.":
        "Disables Start Menu, Settings, and Lock Screen ads as well as silent installation of promoted apps.",
    "يجعل البحث في قائمة ابدأ محلياً فقط، فيصبح أسرع ولا يرسل ما تكتبه للإنترنت.":
        "Keeps Start Menu search strictly local — faster results without sending queries to Bing.",
    "يوقف النوافذ التي تطلب رأيك في Windows.":
        "Disables periodic Windows feedback pop-up prompts.",
    "يمنع إرسال عينات مما تكتبه بلوحة المفاتيح أو القلم لتحسين التعرف.":
        "Stops Windows from collecting typing and inking telemetry samples.",
    "يضبط سياسة جمع البيانات على أقل مستوى تسمح به نسخة Windows.":
        "Sets Windows diagnostic telemetry collection to the lowest level supported by your edition.",
    "جهازك على إصدار Insider (build 26300)، وقد يطلب برنامج Insider بيانات تشخيص كاملة؛ هذا الخيار قد يوقف وصول التحديثات التجريبية.":
        "Note: Windows Insider Preview builds may require full diagnostic data to continue receiving preview updates.",
    "يمنع Windows من حفظ ورفع سجل البرامج والملفات التي تفتحها.":
        "Prevents Windows from recording and uploading your app and file activity history.",
    "يزيل لوحة الأخبار والطقس، وهي تستهلك ذاكرة عبر Edge WebView2.":
        "Disables the Widgets/News panel, freeing background Edge WebView2 memory.",
    "يوقف مساعد Copilot المدمج وميزة Recall التي تلتقط صوراً للشاشة.":
        "Disables built-in Windows Copilot policies and Recall AI screenshot indexing.",
    "تطبيق Copilot الحديث يمكن إلغاء تثبيته من الإعدادات إذا بقي ظاهراً.":
        "The standalone Copilot app can also be uninstalled from App Debloater or Settings if still visible.",
    "لا يرسل Windows تقارير الأعطال إلى Microsoft.":
        "Prevents Windows from sending crash reports to Microsoft.",
    "يعطّل مهام Windows الخلفية التي تجمع بيانات التوافق والاستخدام وتقارير الأخطاء تلقائياً.":
        "Disables background Windows scheduled tasks that collect telemetry, compatibility, and CEIP usage data.",
    "يمكن إعادة تفعيل كل هذه المهام بضغطة «تراجع».":
        "All scheduled tasks can be re-enabled anytime with one click on Undo.",
    "يعطّل مهام DmClient وMapsUpdate التي تعمل دورياً في الخلفية.":
        "Disables periodic background DmClient feedback and MapsUpdate scheduled tasks.",
    "تجمع بيانات الاستخدام وترسلها إلى Microsoft باستمرار.":
        "Continuously collects Windows usage telemetry and uploads it to Microsoft.",
    "خدمة مساعدة للقياس عن بعد، ولا يحتاجها المستخدم العادي.":
        "Helper WAP Push routing service used for telemetry; unnecessary for regular users.",
    "لا يلزم إلا إذا كنت تستخدم تطبيق خرائط Windows بدون إنترنت.":
        "Only needed if you download offline maps inside the Windows Maps app.",
    "تخص أجهزة العرض في المحلات فقط.":
        "Used exclusively for retail store display PCs.",
    "غير مستخدمة على أغلب الأجهزة.":
        "Legacy Windows Fax service, unused on almost all modern PCs.",
    "تحمّل البرامج مسبقاً في الذاكرة. على أقراص NVMe فائدتها قليلة، وقد تزيد ضغط الذاكرة.":
        "Preloads apps into RAM. On fast NVMe SSDs it adds minimal benefit and can increase background disk/RAM usage.",
    "قد يصبح أول فتح لبعض البرامج أبطأ قليلاً.":
        "Cold launches of some large apps may be slightly slower.",
    "تفهرس الملفات باستمرار وتستهلك القرص. إيقافها يقلل الحمل على القرص.":
        "Continuously indexes files on disk. Disabling reduces background disk I/O.",
    "سيصبح البحث في قائمة ابدأ ومستكشف الملفات وOutlook أبطأ بكثير.":
        "Search in Start Menu, File Explorer, and Outlook will become much slower.",
    "عطّلها فقط إذا لم تكن لديك طابعة.":
        "Disable only if you do not use a printer.",
    "لن تعمل الطباعة ولا «الطباعة إلى PDF» حتى تتراجع.":
        "Printing and 'Print to PDF' will stop working until you undo this tweak.",
    "خدمات تسجيل الدخول والحفظ لألعاب Xbox وGame Pass.":
        "Authentication and cloud save services for Xbox and Game Pass games.",
    "لا تعطلها إذا كنت تلعب ألعاب Game Pass أو تستخدم يد Xbox.":
        "Do not disable if you play Xbox/Game Pass games or use an Xbox controller.",
    "تعطيلها يمنع التطبيقات من معرفة موقعك.":
        "Disabling prevents Windows apps from querying your geographic location.",
    "الطقس والخرائط و«العثور على جهازي» لن تحدد موقعك تلقائياً.":
        "Weather, Maps, and Find My Device will not auto-detect your location.",

    # ---- Common backend errors, backup, scheduler, status ----
    "لا توجد مشاكل واضحة. النظام في حالة جيدة.": "All clear — no issues detected. System is healthy.",
    "برنامج التورنت يعمل في الخلفية ويستهلك القرص والإنترنت. أوقفه أثناء النسخ أو الألعاب.":
        "A torrent client is running in the background and using disk/bandwidth. Pause it during copies or gaming.",
    "هذا التعديل يحتاج تشغيل الأداة كمسؤول.": "This tweak requires running PC Boost as Administrator.",
    "لا يوجد سجل تراجع لهذا التعديل.": "No undo log entry exists for this tweak.",
    "التراجع يحتاج تشغيل الأداة كمسؤول.": "Reverting this tweak requires Administrator privileges.",
    "تعذر إنشاء خطة طاقة عالية الأداء.": "Could not create a High/Ultimate Performance power plan.",
    "لم يتم العثور على بطاقة شبكة نشطة.": "No active network adapter found.",
    "لم يتم العثور على بطاقة رسوميات PCI.": "No PCI graphics adapter detected.",
    "التطبيق غير مثبت حالياً.": "This app is not currently installed.",
    "فشلت إزالة التطبيق.": "Failed to remove the application.",
    "لم تتوفر نسخة محلية أو رابط متجر لاستعادة هذا التطبيق.": "No local package or Store link available to restore this app.",
    "هذا العنصر أساسي للحماية ولا يُنصح بتعطيله.": "This startup item is essential for security and cannot be disabled.",
    "تحتاج صلاحيات المسؤول لتعديل هذا العنصر.": "Administrator privileges are required to modify this item.",
    "محمي: لا يمكن حذف مجلدات النظام من هذه الأداة.": "Protected: Windows system directories cannot be deleted.",
    "يحتاج تشغيل الأداة كمسؤول.": "Administrator privileges are required.",
    "تشغيل TRIM للـ SSD يحتاج صلاحيات المسؤول.": "Running SSD TRIM requires Administrator privileges.",
    "لم يتم العثور على أقسام SSD لتشغيل TRIM عليها.": "No SSD volumes found to run TRIM on.",
    "تغيير DNS يحتاج تشغيل الأداة كمسؤول.": "Changing DNS requires Administrator privileges.",
    "تحسين TCP يحتاج تشغيل الأداة كمسؤول.": "Optimizing TCP/IP requires Administrator privileges.",
    "إعادة ضبط الشبكة تحتاج تشغيل الأداة كمسؤول.": "Resetting the network stack requires Administrator privileges.",
    "تفعيل جدول الصيانة التلقائية يحتاج تشغيل الأداة كمسؤول.": "Enabling weekly auto maintenance requires Administrator privileges.",
    "إلغاء جدول الصيانة يحتاج تشغيل الأداة كمسؤول.": "Disabling weekly maintenance requires Administrator privileges.",
    "فشل إنشاء مهمة الجدولة.": "Failed to create the scheduled task.",
    "لا يوجد تركيز نشط حالياً.": "No active Focus session to stop.",
    "التحكم المباشر بسرعة المراوح يتطلب تشغيل الأداة كمسؤول.": "Direct GPU fan speed control requires Administrator privileges.",
    "تعذر ضبط مراوح كرت الشاشة عبر تعريف NVIDIA.": "Could not adjust GPU fans through the NVIDIA driver.",
    "لم يتمكن Windows من إنشاء تقرير البطارية (غالباً الجهاز مكتبي بدون بطارية).":
        "Windows could not generate a battery report (desktop PC without a battery).",
    "تم إنشاء نقطة الاستعادة بنجاح.": "System Restore Point created successfully.",
    "لم تُنشأ نقطة جديدة: Windows يسمح بنقطة واحدة كل 24 ساعة، وتوجد نقطة حديثة يمكن استخدامها.":
        "Skipped: Windows allows one restore point every 24 hours, and a recent point already exists.",
    "تم تفعيل حماية النظام على C:.": "System Protection enabled on drive C:.",
    "ملف الإعدادات غير صالح.": "Invalid profile JSON file.",
    "لم يتم تحديد مستودع GitHub بعد.": "GitHub repository is not configured yet.",
    "حجم التحديث يتجاوز الحد الأقصى المسموح.": "Update package exceeds the maximum allowed size.",
    "الأرشيف لا يحتوي على بنية PC Boost الصحيحة (main.py مفقود).": "Archive does not contain a valid PC Boost layout (missing main.py).",
    "لم يتم العثور على إصدار (Release) في هذا المستودع على GitHub.": "No GitHub Release found in this repository.",
    "أدخل اسم مستودع GitHub بصيغة: owner/repo (مثال: mustafa/pc-boost)":
        "Enter the GitHub repository as owner/repo (e.g. mustafaalhaj/PC_Boost).",
    "تمت استعادة التحكم التلقائي بالمراوح.": "Automatic fan control restored.",
    "تم إلغاء التعزيز واستعادة الإعدادات الأصلية والمراوح التلقائية.": "Hardware boost disengaged; original settings and Auto fans restored.",
    "تم تطبيق حزمة كسر الاستجابة والتعزيز الاحترافي (CPU / RAM / GPU / Fans).": "Extreme Hardware Boost engaged (CPU / RAM / GPU / Fans).",
    "تمت إعادة تشغيل مستكشف الملفات.": "Windows Explorer restarted.",
    "لا توجد خوادم Gradle تعمل.": "No active Gradle daemons found.",
    "لم أجد OneDrive.exe.": "OneDrive.exe was not found.",
    "تم إيقاف OneDrive مؤقتاً. شغّله مجدداً من زر «تشغيل OneDrive» أو بعد إعادة التشغيل.":
        "OneDrive paused. Resume anytime via 'Start OneDrive' or after reboot.",
    "تم تشغيل OneDrive.": "OneDrive started.",
    "تم إيقاف خدمة الفهرسة WSearch مؤقتاً.": "Windows Search (WSearch) indexing paused temporarily.",
    "تم إيقاف التشغيل التلقائي لـ PC Boost مع Windows.": "Windows auto-start disabled.",
    "تم تفعيل التشغيل التلقائي الدائم بصلاحيات المسؤول (بدون رسائل UAC لاحقاً).":
        "Permanent elevated Windows auto-start enabled (no future UAC prompts).",
    "تم تفعيل التشغيل التلقائي لـ PC Boost مع Windows.": "Windows auto-start enabled.",
    "تم تفعيل التشغيل التلقائي في الوضع العادي (بدون نافذة UAC).": "Standard Windows auto-start enabled.",
    "تم مسح ذاكرة DNS المؤقتة.": "DNS cache flushed.",
    "تم تحسين إعدادات TCP/IP.": "TCP/IP settings optimized.",
    "تمت إعادة ضبط Winsock وTCP/IP. أعد تشغيل الجهاز لتفعيل التغيير بالكامل.":
        "Winsock & TCP/IP reset. Reboot your PC to apply completely.",
    "تم إيقاف وحذف جدول الصيانة الأسبوعية التلقائية.": "Weekly maintenance schedule disabled.",
    "تم إنشاء نقطة استعادة للنظام.": "System Restore Point created.",
    "تم تفعيل حماية النظام على القرص C:.": "System Protection enabled on C:.",
    "جاري فحص صحة صورة النظام (DISM CheckHealth)...": "Running DISM CheckHealth...",
    "انتهى DISM CheckHealth.": "DISM CheckHealth finished.",
    "جاري إصلاح صورة النظام (DISM RestoreHealth) — قد يستغرق عدة دقائق...": "Running DISM RestoreHealth (may take several minutes)...",
    "انتهى DISM RestoreHealth.": "DISM RestoreHealth finished.",
    "جاري تنظيف مخزن مكونات Windows (WinSxS Cleanup)...": "Running WinSxS component cleanup...",
    "انتهى تنظيف مكونات Windows.": "WinSxS component cleanup finished.",
    "جاري فحص وإصلاح ملفات النظام (sfc /scannow) — قد يستغرق عدة دقائق...": "Running SFC /scannow (may take several minutes)...",
    "انتهى فحص SFC.": "SFC /scannow finished.",
    "جاري تطبيق تحديث PC Boost وإعادة التشغيل تلقائياً...": "Applying PC Boost update and restarting automatically...",
    "تمت استعادة النسخة السابقة من PC Boost تلقائياً بعد فشل إقلاع التحديث.":
        "Rolled back to previous PC Boost build automatically after startup check failed.",
}

_AR_FOLDER_MAP = {"سطح المكتب": "Desktop", "المستندات": "Documents", "الصور": "Pictures"}
_AR_UNIT_MAP = {"يوم": "d", "ساعة": "h", "دقيقة": "m"}


def _en_folders(s: str) -> str:
    for ar, en in _AR_FOLDER_MAP.items():
        s = s.replace(ar, en)
    return s.replace("، ", ", ")


def _en_uptime(s: str) -> str:
    s = s.replace(" و ", " ")
    for ar, en in _AR_UNIT_MAP.items():
        s = s.replace(f" {ar}", en)
    return s


_PATTERNS: list[tuple[re.Pattern, object]] = [
    (re.compile(r"^يمكن تحرير حوالي (.+)$"), r"Reclaimable: ~\1"),
    (re.compile(r"^المتاح (.+) من (.+)$"), r"Free \1 of \2"),
    (re.compile(r"^تحديثات متاحة: (\d+)$"), r"Updates available: \1"),
    (re.compile(r"^جميع البرامج محدّثة ✔$"), "All apps are up to date ✔"),
    (re.compile(r"^يتعرف تلقائياً على أكثر من (\d+) لعبة شهيرة، ويمكنك إضافة ملفات \.exe إضافية:$"),
     r"Auto-detects \1+ popular PC games. Add custom .exe names below (comma-separated):"),
    (re.compile(r"^الإصدار الحالي: PC Boost v([\d.]+)\s*•\s*أدخل مستودع GitHub.*$"),
     r"Current version: PC Boost v\1  •  Enter GitHub repository (owner/repo) to check releases:"),
    (re.compile(r"^DNS الحالي لـ (.+?):\s*(.+)$"), r"Current DNS for \1:  \2"),
    (re.compile(r"^DNS الحالي: —$"), "Current DNS: —"),
    (re.compile(r"^النقل: (.+)/ث\s*•\s*التشغيل: (.+)$"), r"Throughput: \1/s  •  Uptime: \2"),
    (re.compile(r"^(.+)  \((\d+) ملف\)$"), r"\1  (\2 files)"),
    (re.compile(r"^الذاكرة شبه ممتلئة: المتاح (.+?) فقط من (.+?)\..*$"),
     r"RAM is critically full: only \1 free out of \2. Close heavy apps in Processes."),
    (re.compile(r"^الذاكرة مرتفعة الاستخدام \((\d+)%\)\.?(.*)$"),
     r"High RAM usage (\1%). Use Clean RAM or close unused heavy apps."),
    (re.compile(r"^القرص (.+?) ممتلئ تقريباً \(المتبقي (.+?)\)\..*$"),
     r"Drive \1 is nearly full (\2 free). Low free space slows read/write speed."),
    (re.compile(r"^المساحة الحرة على (.+?) قليلة \((.+?)\)\.$"),
     r"Low free space on \1 (\2 remaining)."),
    (re.compile(r"^المجلدات التالية داخل OneDrive وتُزامن مع كل نسخ: (.+?)\..*$"),
     lambda m: f"Folders inside OneDrive sync on every copy: {_en_folders(m.group(1))}. Pause sync during large transfers."),
    (re.compile(r"^خطة الطاقة الحالية «(.+?)»\..*$"),
     lambda m: f"Current power plan: '{translate(m.group(1))}'. High Performance is faster on desktops."),
    (re.compile(r"^الملفات المؤقتة كبيرة \(حوالي (.+?) أو أكثر\)\..*$"),
     r"Large temp files (~\1). Clean them in Deep Cleaner."),
    (re.compile(r"^(\d+) عمليات java تستهلك (.+?)\..*$"),
     r"\1 Java processes use \2. Stop idle Gradle daemons if unused."),
    (re.compile(r"^(\d+) برامج تعمل مع بدء التشغيل\..*$"),
     r"\1 startup apps enabled. Disable unnecessary ones in Startup Matrix."),
    (re.compile(r"^الجهاز يعمل منذ (.+?) بدون إعادة تشغيل\..*$"),
     lambda m: f"System uptime is {_en_uptime(m.group(1))} without rebooting. A restart frees locked kernel memory."),
    (re.compile(r"^↻ يتطلب إعادة تشغيل مستكشف الملفات$"), "↻ Requires Explorer restart"),
    (re.compile(r"^↻ يتطلب تسجيل الخروج$"), "↻ Requires sign-out"),
    (re.compile(r"^↻ يتطلب إعادة تشغيل الجهاز$"), "↻ Requires PC restart"),
    # ---- Scheduler, backup, errors & live terminal log patterns ----
    (re.compile(r"^تمت جدولة الصيانة التلقائية كل (\S+) الساعة (\S+)\.$"),
     r"Weekly maintenance scheduled every \1 at \2."),
    (re.compile(r"^تم تفعيل الصيانة الأسبوعية التلقائية \((\S+) الساعة (\S+)\)\.$"),
     r"Weekly auto maintenance enabled (\1 at \2)."),
    (re.compile(r"^تعذر إنشاء نقطة استعادة \(قد تكون حماية النظام معطلة على C:\)\. (.*)$"),
     r"Could not create restore point (System Protection may be off on C:). \1"),
    (re.compile(r"^فشل نقل العنصر إلى سلة المحذوفات \(رمز الخطأ (\d+)\)\.$"),
     r"Failed to move item to Recycle Bin (error code \1)."),
    (re.compile(r"^لم يتم العثور على عمليات نشطة للتطبيق «(.+?)».*$"),
     r"No active processes found for '\1' or access denied."),
    (re.compile(r"^تم تطبيق: (.+?)(?: \((.+)\))?$"),
     lambda m: f"Applied: {translate(m.group(1))}" + (f" ({translate(m.group(2))})" if m.group(2) else "")),
    (re.compile(r"^تم التراجع عن: (.+)$"), lambda m: f"Reverted: {translate(m.group(1))}"),
    (re.compile(r"^تم تفعيل (.+?)\.$"), lambda m: f"Activated: {translate(m.group(1))}."),
    (re.compile(r"^تم إلغاء «(.+?)» واستعادة الحالة السابقة\.$"),
     lambda m: f"Reverted '{translate(m.group(1))}' and restored previous state."),
    (re.compile(r"^تنظيف «(.+?)»: تم تحرير (.+?) \((\d+) ملف(.*)\)\.$"),
     lambda m: f"Cleaned '{translate(m.group(1))}': freed {m.group(2)} ({m.group(3)} files)."),
    (re.compile(r"^تم تفريغ سلة المحذوفات \((.+?)\)\.$"), r"Recycle Bin emptied (\1)."),
    (re.compile(r"^تم مسح ذاكرة تحسين التسليم \((.+?)\)\.$"), r"Delivery Optimization cache cleared (\1)."),
    (re.compile(r"^تخطي «(.+?)»: يحتاج صلاحيات المسؤول\.$"),
     lambda m: f"Skipped '{translate(m.group(1))}': Administrator rights required."),
    (re.compile(r"^تم إغلاق (\d+) عملية\.(.*)$"), r"Ended \1 process(es)."),
    (re.compile(r"^تفعيل بدء التشغيل: (.+)$"), r"Enabled startup item: \1"),
    (re.compile(r"^تعطيل بدء التشغيل: (.+)$"), r"Disabled startup item: \1"),
    (re.compile(r"^تحليل المساحة \((.+?)\): (.+?) في ([\d,]+) ملف \(([\d.]+) ث\)\.$"),
     r"Disk scan (\1): \2 across \3 files (\4s)."),
    (re.compile(r"^تم النقل إلى سلة المحذوفات: (.+)$"), r"Moved to Recycle Bin: \1"),
    (re.compile(r"^تم ضبط DNS على: (.+)$"), lambda m: f"DNS set to: {translate(m.group(1))}"),
    (re.compile(r"^جاري تشغيل TRIM للقرص (.+?)\.\.\.$"), r"Running SSD TRIM on \1..."),
    (re.compile(r"^اكتمل TRIM للأقراص: (.+)\.$"), r"SSD TRIM completed for drives: \1."),
    (re.compile(r"^تمت إزالة التطبيق: (.+)$"), lambda m: f"Removed app: {translate(m.group(1))}"),
    (re.compile(r"^تمت استعادة التطبيق من الملفات المحلية: (.+)$"), lambda m: f"Restored app locally: {translate(m.group(1))}"),
    (re.compile(r"^تم فتح صفحة «(.+?)» في متجر Microsoft.*$"), lambda m: f"Opened '{translate(m.group(1))}' in Microsoft Store."),
    (re.compile(r"^تم حفظ نسخة احتياطية من (\d+) مفتاح ريجستري في: (.+)$"), r"Backed up \1 registry key(s) to: \2"),
    (re.compile(r"^تم تصدير تقرير فحص النظام إلى: (.+)$"), r"Exported HTML system report to: \1"),
    (re.compile(r"^تم تحرير (.+?) من الذاكرة.*$"), r"Freed \1 of RAM."),
    (re.compile(r"^اختبار السرعة \((.+?)\): كتابة (.+?) • قراءة (.+?) • ملفات صغيرة (.+?)/ث • معالج (.+)$"),
     r"Benchmark (\1): Write \2 • Read \3 • Small \4/s • CPU \5"),
    (re.compile(r"^تم تفعيل تركيز الطاقة على «(.+?)»:.*$"), r"Focus Mode engaged on '\1'."),
    (re.compile(r"^تم إيقاف تركيز الطاقة عن «(.+?)».*$"), r"Focus Mode stopped for '\1'; processes restored."),
    (re.compile(r"^تمت إضافة «(.+?)» إلى مفضلة التركيز التلقائي\.$"), r"Added '\1' to Auto-Focus watchlist."),
    (re.compile(r"^تمت إزالة «(.+?)» من مفضلة التركيز التلقائي\.$"), r"Removed '\1' from Auto-Focus watchlist."),
    (re.compile(r"^تم تحميل وفحص التحديث بنجاح \((.+?) build (\d+)\)\.$"),
     r"Update downloaded and verified (\1 build \2)."),
    (re.compile(r"^فحص تحديثات GitHub \((.+?)\): الحالي (.+?)، الأحدث (.+?)\.$"),
     r"GitHub update check (\1): current \2, latest \3."),
    (re.compile(r"^تعذر قراءة ملف التحديث من GitHub \((\d+)\)\.$"), r"Could not fetch GitHub update manifest (HTTP \1)."),
    (re.compile(r"^لم يتم العثور على المستودع أو الفرع \((.+?)\)\.$"), r"Repository or branch not found (\1)."),
    (re.compile(r"^خطأ من GitHub API \((\d+)\)\.$"), r"GitHub API error (HTTP \1)."),
    (re.compile(r"^تعذر الاتصال بـ GitHub: (.*)$"), r"Could not connect to GitHub: \1"),
    (re.compile(r"^\[الصيانة التلقائية\] تم تحرير (.+?)( \+ .*)?$"),
     lambda m: f"[Auto Maintenance] Freed {m.group(1)}" + (" + SSD TRIM completed." if m.group(2) else ".")),
    (re.compile(r"^تم تفعيل التبريد الأقصى \((.+)\)\.$"), r"Max Cooling enabled (\1)."),
    (re.compile(r"^تمت إعادة تشغيل الخدمة (.+?)\.$"), r"Restarted service \1."),
    (re.compile(r"^\[تحديث الإقلاع\] (.*)$"), r"[Boot Update] \1"),
    (re.compile(r"^تعذر تشغيل التحديث: (.*)$"), r"Update failed: \1"),
]


def translate(text: str) -> str:
    if not text or not isinstance(text, str):
        return text
    hit = EXACT.get(text)
    if hit is not None:
        return hit
    for pat, repl in _PATTERNS:
        m = pat.match(text)
        if m:
            return repl(m) if callable(repl) else pat.sub(repl, text)
    return text
