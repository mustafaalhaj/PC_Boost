"""French translation table for PC Boost backend (modes, tweaks, cleaner, debloater, alerts)."""
from __future__ import annotations

import re

from . import i18n_en

EXACT: dict[str, str] = {
    # ---- Modes ----
    "الحزمة الآمنة الشاملة (Safe Pack)": "Pack Sécurisé Complet (Safe Pack)",
    "تطبّق كل التعديلات الآمنة المستحسنة (أداء + خصوصية + خدمات) بضغطة واحدة بدون أي مخاطرة.":
        "Applique toutes les optimisations sûres recommandées (perf + vie privée + services) en un clic, sans risque.",
    "الحزمة المتوسطة الاحترافية (Balanced Pack)": "Pack Équilibré Pro (Moyen)",
    "مزيج قوي ومتوازن: كل الحزمة الآمنة + تحسينات SSD وGPU والشبكة بدون زيادة حرارة أو إيقاف حماية.":
        "Équilibre optimal : Pack Sécurisé + optimisations SSD, GPU et réseau sans hausse de chaleur.",
    "وضع النسخ ونقل الملفات السريع (Fast Copy)": "Mode Copie Rapide Pro (Fast Copy)",
    "مصمم خصيصاً لتسريع نسخ ونقل الملفات الضخمة والألعاب والمشاريع (خصوصاً إلى سطح المكتب).":
        "Conçu pour accélérer les transferts de gros fichiers et jeux (notamment vers le Bureau/disques).",
    "حزمة الألعاب الاحترافية (Gaming Pro)": "Pack Gaming Pro (Faible Latence)",
    "يطلق قوة المعالج والكرت والشبكة بأقل زمن استجابة (Input Lag / Ping) ويوقف المشتتات.":
        "Libère CPU, GPU, réseau et timer 0,5 ms pour une latence minimale et met en pause les tâches d'arrière-plan.",
    "حزمة أقصى أداء للنظام (Max Everything)": "Pack Performance Maximale (Ultra Max)",
    "أقوى حزمة شاملة للنظام والعتاد والشبكة والتخزين في الأداة (بدون تثبيت خمول CPU أو ضوضاء مراوح).":
        "Pack système complet maximal (CPU/RAM/SSD/GPU/Réseau + timer 0,5 ms) sans bruit de ventilateurs.",
    "وضع التيربو الاحترافي الخارق 🔥 (Extreme Turbo)": "Mode Extreme Turbo Overclock 🔥 (Max + Ventilateurs 100%)",
    "الأقوى إطلاقاً: يفعل كل قوة الجهاز — جميع التويكات + كسر السرعة + قفل بوست الكرت + خيار المراوح 100%.":
        "Le plus puissant : active TOUS les réglages extrêmes + Overclock + verrouillage Boost GPU + ventilateurs 100%.",

    # ---- Mode bullets ----
    "تفعيل خطة الطاقة «الأداء الفائق» وتسريع الواجهة والقوائم والإقلاع":
        "Activer le mode Performances Ultimes, accélérer les menus, effets visuels et démarrage",
    "تفعيل وضع الألعاب وإيقاف Game DVR ومنع الإعلانات والبحث الشبكي في ابدأ":
        "Activer le Mode Jeu, désactiver Game DVR, les publicités et la recherche Bing",
    "تعطيل خدمات التتبع الآمنة غير الضرورية (DiagTrack، MapsBroker، Fax...)":
        "Désactiver les services de télémétrie sûrs (DiagTrack, MapsBroker, Fax...)",
    "إيقاف خوادم Gradle الخاملة وتفريغ الذاكرة (RAM + Standby)":
        "Arrêter les démons Gradle inactifs et purger la RAM + Standby",
    "آمنة 100% — وزر «إلغاء الوضع» يعيد كل شيء لحالته الأصلية":
        "100% sûr — le bouton « Annuler » restaure l'état exact d'origine",
    "كل تعديلات الحزمة الآمنة + تسريع NTFS/NVMe (LastAccess + 8.3 + memoryusage=2)":
        "Tout le Pack Sécurisé + accélération NTFS/NVMe (LastAccess + 8.3 + memoryusage=2)",
    "تفعيل HAGS + DirectX Flip VRR + إيقاف MPO + أولوية MMCSS Pro":
        "Activer HAGS + DirectX Flip VRR + désactiver MPO + priorité MMCSS Pro",
    "منع تعليق USB وتوفير طاقة الشبكة ومنع عمل Chrome/Edge بالخلفية":
        "Désactiver la suspension USB, l'économie réseau et l'arrière-plan Chrome/Edge",
    "تعطيل مهام التتبع المجدولة وإيقاف P2P لتحديثات Windows + تفريغ RAM":
        "Désactiver les tâches de télémétrie, le P2P Windows Update et purger la RAM",
    "لا يرفع حرارة الخمول — مناسب للاستخدام اليومي الدائم مع تراجع كامل":
        "N'augmente pas la chaleur au repos — idéal au quotidien avec retour complet",

    # ---- Tweaks titles ----
    "خطة طاقة «الأداء الفائق»": "Plan d'alimentation Performances Ultimes",
    "المؤثرات البصرية: أفضل أداء": "Effets visuels : Meilleures performances",
    "إيقاف الشفافية": "Désactiver les effets de transparence",
    "تسريع ظهور القوائم": "Accélérer l'affichage des menus (50 ms)",
    "إلغاء تأخير برامج بدء التشغيل": "Supprimer le délai de démarrage des applications",
    "تفعيل وضع الألعاب": "Activer le Mode Jeu Windows",
    "إيقاف التسجيل الخلفي للألعاب (Game DVR)": "Désactiver l'enregistrement Game DVR",
    "قائمة النقر الأيمن الكلاسيكية (Windows 11)": "Menu contextuel classique Windows 11",
    "تسريع إيقاف التشغيل": "Arrêt plus rapide des applications",
    "تحسين SSD/NTFS: إيقاف تحديث وقت آخر وصول": "SSD/NTFS : Désactiver LastAccess",
    "تحسين NTFS: إيقاف أسماء الملفات القصيرة (8.3)": "NTFS : Désactiver les noms courts 8.3",
    "تقليل زمن استجابة الشبكة للألعاب (تعطيل Nagle)": "Réduire la latence réseau (Désactiver Nagle)",
    "منع تطبيقات المتجر من العمل في الخلفية": "Bloquer les apps Store en arrière-plan",
    "جدولة معالج الرسوميات بالعتاد (HAGS)": "Planification GPU matérielle (HAGS)",
    "تحسين استجابة النظام والشبكة": "Réactivité multimédia système et réseau",
    "إيقاف السبات (Hibernate)": "Désactiver la veille prolongée (Hibernate)",
    "إلغاء إيقاف أنوية المعالج (CPU Core Unparking)": "Déparquage des cœurs CPU (100% actifs)",
    "إيقاف خنق طاقة المعالج للتطبيقات (Disable Power Throttling)": "Désactiver le Power Throttling CPU",
    "أولوية قصوى لاستجابة البرامج والألعاب (Win32Priority 0x26)": "Priorité premier plan (Win32Priority 0x26)",
    "أولوية GPU والمعالج والقرص للألعاب (MMCSS Pro)": "Priorité Jeux MMCSS Pro (GPU/CPU/Disque)",
    "تفعيل MSI Mode لبطاقة الرسوميات (خفض DPC Latency)": "Activer le mode MSI GPU (Latence DPC réduite)",
    "إيقاف Multi-Plane Overlay (MPO) لمنع التقطيع والوميض": "Désactiver Multi-Plane Overlay (MPO)",
    "تحسين عرض الألعاب (DirectX Flip Model + VRR)": "Optimisation DirectX Flip Model + VRR",
    "إيقاف تسارع الماوس (Raw 1:1 Precision)": "Désactiver l'accélération souris (Raw 1:1)",
    "توسيع ذاكرة نظام الملفات NTFS (تسريع نسخ آلاف الملفات)": "Étendre le cache mémoire NTFS (memoryusage=2)",
    "إبقاء نواة النظام والتعريفات في الذاكرة (DisablePagingExecutive)": "Garder le noyau & pilotes en RAM",
    "إيقاف تعليق منافذ USB (سرعة مستقرة للفلاشات والماوس)": "Désactiver la suspension sélective USB",
    "إيقاف توفير الطاقة لبطاقة الشبكة (ثبات Ping ومنع التقطع)": "Désactiver l'économie d'énergie réseau",
    "منع Chrome وEdge من العمل في الخلفية بعد الإغلاق": "Stopper Chrome & Edge en arrière-plan",
    "إيقاف رفع تحديثات Windows لأجهزة أخرى (P2P Off)": "Désactiver le partage P2P Windows Update",
    "إيقاف ضغط الذاكرة (Disable Memory Compression)": "Désactiver la compression mémoire",
    "إيقاف عزل النواة للألعاب (Memory Integrity / HVCI Off)": "Désactiver l'isolation du noyau (HVCI)",
    "إطلاق استجابة المعالج القصوى (EPP 0 + Turbo 100% + P/E)": "Réactivité CPU maximale (EPP 0 + Turbo 100%)",
    "تثبيت تردد المعالج ومنع الخمول (Disable C-States Idle)": "Verrouiller fréquences CPU (C-States Off)",
    "إلغاء توفير طاقة PCIe لكرت الشاشة وSSD (ASPM Off)": "Désactiver l'économie PCIe (ASPM Off)",
    "أولوية عالية لمقاطعات كرت الشاشة (GPU MSI High Priority)": "Priorité haute interruptions GPU MSI",
    "تخصيص جدولة المعالج الكاملة للألعاب (SystemResponsiveness 0)": "Priorité totale planificateur Jeux (SysResp=0)",
    "رفع حد قفل صفحات الذاكرة للإدخال/الإخراج (IoPageLockLimit)": "Augmenter IoPageLockLimit RAM (128 Mo)",
    "تفعيل التيربو الهجومي والتبريد النشط للمعالج (Aggressive + Active Cooling)":
        "Turbo Boost agressif + Refroidissement actif (SYSCOOLPOL=1)",
    "أقصى تثبيت وصعود للتيربو على المعالج (IdealAggressive + Turbo Hold)":
        "Maintien Turbo maximal (PERFINCPOL=IdealAggressive + Unpark)",
    "منع خمول أقراص NVMe وSSD (Disk Idle Off)": "Désactiver la mise en veille NVMe / SSD",
    "إيقاف Prefetch/Superfetch لأقراص NVMe/SSD": "Désactiver Prefetch / Superfetch pour SSD/NVMe",
    "تسريع بروتوكول TCP/IP والمنافذ للألعاب والتحميل (TCP Pro)":
        "Optimisation TCP/IP Pro (Tcp1323 + SACK + MaxUserPort)",
    "رفع أولوية مؤقت النظام الحقيقي (IRQ8 Priority)": "Priorité haute horloge temps réel IRQ8",
    "زيادة مهلة استقرار تعريف كرت الشاشة (TdrDelay 10s)": "Délai stabilité pilote GPU (TdrDelay 10s)",
    "إيقاف معرّف الإعلانات": "Désactiver l'ID publicitaire",
    "إيقاف التجارب المخصصة": "Désactiver les expériences personnalisées",
    "إيقاف الاقتراحات والإعلانات في Windows": "Désactiver les publicités et suggestions Windows",
    "إيقاف بحث Bing في قائمة ابدأ": "Désactiver la recherche Web Bing",
    "إيقاف طلبات التقييم والملاحظات": "Désactiver les demandes de commentaires",
    "إيقاف جمع بيانات الكتابة والحبر": "Désactiver la télémétrie de saisie",
    "تقليل بيانات التشخيص (Telemetry) للحد الأدنى": "Réduire la télémétrie au minimum",
    "إيقاف سجل النشاط": "Désactiver l'historique d'activité",
    "إيقاف الأدوات (Widgets) والأخبار": "Désactiver Widgets & Actualités",
    "إيقاف Copilot وRecall": "Désactiver Copilot et Recall",
    "إيقاف تقارير الأخطاء لـ Microsoft": "Désactiver les rapports d'erreurs Windows",
    "تعطيل مهام الجدولة الخاصة بالتتبع (Scheduled Tasks)": "Désactiver les tâches planifiées de télémétrie",
    "تعطيل مهام الملاحظات والخرائط المجدولة": "Désactiver les tâches de commentaires et cartes",
    "خدمة التتبع والقياس (DiagTrack)": "Service de télémétrie (DiagTrack)",
    "خدمة توجيه رسائل WAP (dmwappushservice)": "Service Push WAP (dmwappushservice)",
    "مدير الخرائط المحملة (MapsBroker)": "Gestionnaire de cartes (MapsBroker)",
    "خدمة العرض التجريبي للمتاجر (RetailDemo)": "Service démo magasin (RetailDemo)",
    "خدمة الفاكس (Fax)": "Service de télécopie (Fax)",
    "خدمة SysMain (Superfetch)": "Service SysMain (Superfetch)",
    "خدمة الفهرسة (Windows Search)": "Indexation Windows Search (WSearch)",
    "خدمة الطباعة (Print Spooler)": "Spouleur d'impression",
    "خدمات Xbox": "Services Xbox",
    "خدمة تحديد الموقع (lfsvc)": "Service de géolocalisation (lfsvc)",

    # ---- Cleaner & Grades & Status ----
    "ممتاز": "Excellent",
    "جيد جداً": "Très bien",
    "متوسط — يحتاج تحسين": "Moyen — à optimiser",
    "ضعيف — يحتاج تسريع": "Faible — boost requis",
    "مساحة الأقراص": "Espace disque",
    "نظافة الملفات المؤقتة": "Fichiers temporaires",
    "بدء التشغيل والطاقة": "Démarrage & Énergie",
    "التحسين واستقرار النظام": "Optimisation & Stabilité",
    "الملفات المؤقتة للمستخدم": "Fichiers temporaires utilisateur",
    "ملفات Windows المؤقتة": "Fichiers temporaires Windows",
    "ملفات تحديثات Windows المحمّلة": "Cache Windows Update",
    "ذاكرة تحسين التسليم (Delivery Optimization)": "Cache d'optimisation de livraison",
    "ذاكرة الصور المصغرة": "Cache des miniatures",
    "ذاكرة الإنترنت المؤقتة (INetCache)": "Cache Internet Windows (INetCache)",
    "ذاكرة Microsoft Edge المؤقتة": "Cache Microsoft Edge",
    "ذاكرة Google Chrome المؤقتة": "Cache Google Chrome",
    "ذاكرة الظلال (DirectX / NVIDIA / AMD)": "Cache Shaders GPU (DirectX / NVIDIA / AMD)",
    "ملفات الأعطال وتقارير الأخطاء": "Vidages mémoire & Rapports d'erreurs",
    "سجلات Windows القديمة": "Anciens journaux CBS/DISM",
    "سجلات Gradle": "Journaux Gradle",
    "سلة المحذوفات": "Corbeille",
    "لا توجد مشاكل واضحة. النظام في حالة جيدة.": "Aucun problème détecté. Le système est en bonne santé.",
}

_PATTERNS: list[tuple[re.Pattern, str]] = [
    (re.compile(r"^القرص (.+?) ممتلئ تقريباً \(المتبقي (.+?)\)\..*$"), r"Le disque \1 est presque plein (\2 libres). Un disque plein ralentit les E/S."),
    (re.compile(r"^المساحة الحرة على (.+?) قليلة \((.+?)\)\.$"), r"Espace libre faible sur \1 (\2)."),
    (re.compile(r"^المجلدات التالية داخل OneDrive وتُزامن مع كل نسخ: (.+?)\..*$"), r"Dossiers synchronisés OneDrive : \1. Mettez en pause lors des gros transferts."),
    (re.compile(r"^خطة الطاقة الحالية «(.+?)»\..*$"), r"Plan actif : « \1 ». Performances élevées recommandé pour PC de bureau."),
    (re.compile(r"^الملفات المؤقتة كبيرة \(حوالي (.+?) أو أكثر\)\..*$"), r"Fichiers temporaires volumineux (~\1). Nettoyez via Nettoyeur."),
    (re.compile(r"^(\d+) عمليات java تستهلك (.+?)\..*$"), r"\1 processus Java utilisent \2. Arrêtez Gradle si inutilisé."),
    (re.compile(r"^(\d+) برامج تعمل مع بدء التشغيل\..*$"), r"\1 applications au démarrage. Désactivez les inutiles."),
    (re.compile(r"^الجهاز يعمل منذ (.+?) بدون إعادة تشغيل\..*$"), r"Fonctionnement continu depuis \1. Un redémarrage libère la mémoire."),
    (re.compile(r"^↻ يتطلب إعادة تشغيل مستكشف الملفات$"), "↻ Redémarrage Explorer requis"),
    (re.compile(r"^↻ يتطلب تسجيل الخروج$"), "↻ Déconnexion requise"),
    (re.compile(r"^↻ يتطلب إعادة تشغيل الجهاز$"), "↻ Redémarrage PC requis"),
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
            return pat.sub(repl, text)
    return i18n_en.translate(text)
