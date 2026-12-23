"""Complete French translation table for PC Boost backend (modes, tweaks, cleaner, debloater, errors, and logs)."""
from __future__ import annotations

import re

from . import i18n_en

EXACT: dict[str, str] = {
    # ---- Modes ----
    "وضع الأداء الأقصى (الحزمة الآمنة)": "Mode Performance Max (Safe Pack)",
    "وضع التيربو الاحترافي 🔥 (Extreme Pro)": "Mode Extreme Turbo Pro 🔥",
    "وضع الألعاب": "Mode Jeu",
    "وضع النسخ السريع": "Mode Copie Rapide",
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

    # ---- Mode bullets (ALL 30 bullets) ----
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
    "إيقاف OneDrive مؤقتاً حتى لا يزاحم النسخ بالرفع السحابي":
        "Mettre en pause OneDrive pour éviter les téléversements pendant la copie",
    "إغلاق برامج التورنت (uTorrent / qBittorrent) لتفريغ عرض نطاق القرص":
        "Fermer les clients torrent (uTorrent / qBittorrent) pour libérer le disque",
    "توسيع كاش NTFS ومنع خمول USB وإيقاف الفهرسة WSearch مؤقتاً (عند صلاحية المسؤول)":
        "Étendre le cache NTFS, désactiver la veille USB et mettre en pause WSearch (Admin)",
    "تحرير الذاكرة (RAM + Standby) لتسريع التخزين المؤقت للنسخ":
        "Purger la RAM et la mémoire Standby pour accélérer la mise en cache des transferts",
    "زر «إلغاء الوضع» يعيد تشغيل OneDrive والفهرسة وكل الإعدادات تلقائياً":
        "Le bouton « Annuler » relance OneDrive, WSearch et restaure tous les réglages",
    "المعالج: خطة الأداء الفائق + Turbo Aggressive + EPP=0 + فك ركن الأنوية P+E":
        "CPU : Performances Ultimes + Turbo Aggressive + EPP=0 + cœurs P+E déparqués",
    "الرسوميات: GPU MSI High + HAGS + PCIe ASPM Off + MMCSS Max + إيقاف MPO":
        "Graphismes : GPU MSI High + HAGS + PCIe ASPM Off + MMCSS Max + MPO désactivé",
    "التحكم والشبكة: ماوس Raw 1:1 + تعطيل Nagle + TCP Pro + إيقاف توفير طاقة NIC/USB":
        "Souris & Réseau : Raw 1:1 + Nagle désactivé + TCP Pro + économie NIC/USB désactivée",
    "النظام: مؤقت النواة الدقيق 0.5ms + إيقاف Game DVR + إيقاف OneDrive وGradle + تفريغ RAM":
        "Système : timer noyau 0,5 ms + Game DVR désactivé + pause OneDrive/Gradle + purge RAM",
    "زر «إلغاء الوضع» يعيد خطة الطاقة والمؤقت وOneDrive وكل الإعدادات":
        "Le bouton « Annuler » restaure l'alimentation, le timer 0,5 ms, OneDrive et tous les réglages",
    "تدمج الحزمة الآمنة + المتوسطة + الألعاب + جميع تعديلات SSD وTCP Pro":
        "Combine Pack Sécurisé + Équilibré + Gaming + toutes les optimisations SSD et TCP Pro",
    "تحسين الذاكرة والنواة (NoPagingExecutive + IoPageLockLimit 128MB + NVMe NoIdle)":
        "Noyau & Mémoire : NoPagingExecutive + IoPageLockLimit 128 Mo + NVMe sans veille",
    "استقرار تعريف الرسوميات (TdrDelay 10s + GPU MSI High + HAGS + ASPM Off)":
        "Stabilité GPU : TdrDelay 10s + GPU MSI High + HAGS + PCIe ASPM désactivé",
    "تشغيل مؤقت النواة الدقيق 0.5ms + تفريغ RAM الكامل + إيقاف Gradle":
        "Activer le timer noyau 0,5 ms + purge RAM complète + arrêt des démons Gradle",
    "نسخة احتياطية كاملة — وزر «إلغاء الوضع» يعيد الجهاز كما كان تماماً":
        "Sauvegarde complète incluse — « Annuler » rétablit votre PC exactement comme avant",
    "يشغّل جميع تعديلات الأداء القصوى (بما فيها منع خمول CPU C-States Off + IRQ8 + Disable Memory Compression)":
        "Active tous les réglages extrêmes (CPU C-States Off + IRQ8 + compression mémoire désactivée)",
    "يفعّل محرك كسر السرعة: Turbo Aggressive + قفل تردد بوست كرت NVIDIA + رفع حد الطاقة":
        "Active le moteur OC : Turbo Aggressive + verrouillage Boost GPU NVIDIA + hausse limite puissance",
    "تفعيل التبريد الأقصى (مراوح كرت الشاشة 100% + Active Cooling) للسيطرة الكاملة على الحرارة":
        "Active le refroidissement maximal (ventilateurs GPU 100% + refroidissement actif système)",
    "مؤقت النواة 0.5ms + إيقاف المشتتات (OneDrive / Torrent / Gradle) + تفريغ RAM":
        "Timer noyau 0,5 ms + pause tâches gênantes (OneDrive / Torrent / Gradle) + purge RAM",
    "زر «إلغاء الوضع» يفك كسر السرعة ويعيد المراوح Auto والمؤقت وكل التعديلات فوراً":
        "« Annuler » déverrouille les fréquences, remet les ventilateurs en Auto et annule tout",

    # ---- Restart badges ----
    "يتطلب إعادة تشغيل مستكشف الملفات": "Redémarrage Explorer requis",
    "يتطلب تسجيل الخروج": "Déconnexion requise",
    "يتطلب إعادة تشغيل الجهاز": "Redémarrage PC requis",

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

    # ---- Tweaks descriptions & warnings (ALL 54 tweaks) ----
    "تفعيل خطة Ultimate/High Performance بدل «متوازن»، فيعمل المعالج بسرعته الكاملة. مناسب للحاسوب المكتبي.":
        "Active le mode Performances Ultimes/Élevées au lieu d'Équilibré pour une réactivité maximale du CPU.",
    "إيقاف الحركات والظلال والتأثيرات مع إبقاء تنعيم الخطوط. يخفف الحمل على الواجهة.":
        "Désactive les animations et ombres des fenêtres tout en conservant le lissage des polices.",
    "إيقاف تأثير الشفافية في شريط المهام وقائمة ابدأ.":
        "Désactive la transparence Acrylique/Mica de la barre des tâches et du menu Démarrer.",
    "تقليل تأخير القوائم الفرعية من 400 إلى 50 ملي ثانية.":
        "Réduit le délai d'affichage des sous-menus de 400 ms à 50 ms pour une navigation instantanée.",
    "يجعل Windows يشغّل برامج بدء التشغيل فوراً بدل الانتظار بعد الدخول.":
        "Supprime le délai artificiel de Windows avant le lancement des apps au démarrage.",
    "يعطي الأولوية للعبة أو البرنامج الذي يعمل في الواجهة.":
        "Priorise les jeux et applications au premier plan tout en réduisant les tâches d'arrière-plan.",
    "يوقف تسجيل الفيديو في الخلفية الذي يستهلك المعالج والقرص أثناء اللعب.":
        "Désactive l'enregistrement vidéo Game DVR en arrière-plan qui consomme CPU, GPU et disque.",
    "يُظهر القائمة الكاملة مباشرة بدون «إظهار المزيد من الخيارات» وبأداء أسرع في مستكشف الملفات.":
        "Restaure immédiatement le menu clic droit complet classique de Windows 11 sans clic supplémentaire.",
    "يقلل وقت انتظار البرامج المعلّقة عند إغلاق الجهاز إلى ثانيتين.":
        "Réduit à 2 secondes le délai d'attente des applications bloquées lors de l'arrêt du PC.",
    "يمنع نظام الملفات من الكتابة على القرص في كل مرة تقرأ فيها ملفاً؛ يسرّع القراءة والنسخ ويطيل عمر SSD.":
        "Empêche NTFS d'écrire la date de dernier accès à chaque lecture — accélère les E/S et préserve le SSD.",
    "يسرّع إنشاء ونسخ المجلدات التي تحتوي على آلاف الملفات الصغيرة (مثل مشاريع البرمجة).":
        "Accélère la création et la copie de dossiers contenant des milliers de petits fichiers.",
    "يؤثر فقط على البرامج القديمة جداً من عصر DOS (16-bit).":
        "N'affecte que les très vieux programmes DOS 16 bits.",
    "يفعّل TcpAckFrequency وTCPNoDelay على بطاقة الشبكة النشطة لتقليل التأخير (Ping/Latency) في الألعاب الأونلاين.":
        "Active TcpAckFrequency et TCPNoDelay sur la carte réseau active pour réduire le ping en jeu.",
    "مخصص لتقليل التأخير؛ قد يقلل قليلاً من كفاءة نقل الملفات الضخمة عبر الشبكة المحلية.":
        "Optimisé pour la faible latence ; peut légèrement réduire le débit des gros transferts LAN.",
    "يمنع تطبيقات Microsoft Store من العمل وهي مغلقة، فيوفر الذاكرة والمعالج.":
        "Empêche les applications du Microsoft Store de tourner en arrière-plan une fois fermées.",
    "قد تتوقف إشعارات بعض التطبيقات مثل WhatsApp وPhone Link وهي مغلقة.":
        "Les notifications de certaines apps Store (WhatsApp, Lien avec le mobile) peuvent se mettre en pause.",
    "يقلل التأخير في الألعاب مع بطاقات NVIDIA/AMD الحديثة.":
        "Réduit la latence en jeu et améliore la fluidité sur les cartes NVIDIA/AMD modernes.",
    "إذا ظهر تقطيع في الألعاب أو البث فتراجع عنه.":
        "En cas de saccades en jeu ou en streaming, annulez simplement ce réglage.",
    "يقلل نسبة المعالج المحجوزة للخلفية ويلغي تقييد الشبكة أثناء تشغيل الوسائط.":
        "Réduit le CPU réservé à l'arrière-plan et supprime la limitation réseau multimédia.",
    "يحذف ملف hiberfil.sys فيحرر عدة غيغابايت من القرص C:.":
        "Supprime hiberfil.sys afin de libérer plusieurs gigaoctets sur le disque C:.",
    "يلغي خياري «السبات» و«بدء التشغيل السريع».":
        "Désactive la veille prolongée et le démarrage rapide Windows.",
    "يبقي جميع أنوية المعالج (i5-13400F P+E) نشطة بنسبة 100% بدون نوم مفاجئ؛ يمنع التقطيع اللحظي في الألعاب والبناء.":
        "Maintient 100% des cœurs CPU (P+E) actifs sans mise en veille soudaine pour éviter les micro-saccades.",
    "يمنع Windows 11 من خفض تردد البرامج في الخلفية والواجهة — ممتاز للحاسوب المكتبي والبرمجة والنسخ والألعاب.":
        "Empêche Windows 11 de brider la fréquence CPU des apps — idéal pour PC de bureau, dev et gaming.",
    "يضبط جدولة المعالج على «استجابة قصيرة ومتغيرة بأولوية عالية للنافذة النشطة» لتقليل التأخير (Input Lag).":
        "Règle le planificateur CPU sur des quanta courts avec priorité élevée au premier plan pour réduire l'input lag.",
    "يرفع أولوية بطاقة الرسوميات (GPU Priority=8) والجدولة (High) والقرص (SFIO High) تلقائياً عند تشغيل الألعاب.":
        "Augmente automatiquement les priorités GPU (8), CPU (High) et disque (SFIO High) dans les jeux.",
    "يحوّل مقاطعات بطاقة الرسوميات إلى Message Signaled Interrupts لتقليل زمن الاستجابة والتقطيع.":
        "Passe les interruptions GPU en mode MSI pour abaisser la latence DPC et supprimer les saccades.",
    "معظم البطاقات الحديثة تدعمه؛ إذا واجهت أي مشكلة في العرض فتراجع عنه.":
        "Supporté par la majorité des GPU récents ; annulez si vous observez un souci d'affichage.",
    "حل معروف وموصى به من NVIDIA/AMD لمشاكل التقطيع والوميض الأسود وبطء Alt-Tab في Windows 11.":
        "Solution recommandée par NVIDIA/AMD contre les saccades, écrans noirs brefs et Alt-Tab lents sous Windows 11.",
    "يفعّل SwapEffectUpgradeEnable وVRR لتقليل تأخير الإطارات في ألعاب Windowed وBorderless.":
        "Active SwapEffectUpgradeEnable et VRR pour réduire la latence en mode fenêtré / sans bordure.",
    "يجعل حركة المؤشر دقيقة بنسبة 1:1 بدون تسارع Windows — أساسي لألعاب التصويب (FPS).":
        "Offre une précision brute 1:1 sans accélération souris Windows — indispensable pour les jeux FPS.",
    "يرفع ذاكرة الكاش الداخلية لنظام الملفات (fsutil memoryusage=2) لتسريع النسخ والفهرسة والمشاريع الضخمة.":
        "Étend le cache système NTFS (memoryusage=2) pour accélérer les grosses copies et projets.",
    "يمنع Windows من تفريغ ملفات النواة والتعريفات إلى القرص الصلب، فيرفع سرعة الاستجابة مع 16 GB RAM.":
        "Maintient le noyau et les pilotes en RAM physique au lieu du fichier d'échange (idéal avec 16 Go+ RAM).",
    "يمنع Windows من تقليل طاقة منافذ USB أثناء نسخ الملفات من فلاشة أو استخدام الماوس والسماعة.":
        "Empêche Windows de couper l'alimentation des ports USB pendant les transferts ou le jeu.",
    "يمنع Windows من إطفاء أو تخفيض طاقة بطاقة Ethernet/Wi-Fi أثناء اللعب أو التحميل.":
        "Empêche Windows de mettre la carte Ethernet/Wi-Fi en veille pendant les jeux ou téléchargements.",
    "يوقف Edge Startup Boost وعمليات Chrome الخلفية التي تستهلك RAM وCPU حتى بعد إغلاق المتصفح.":
        "Désactive Edge Startup Boost et les tâches d'arrière-plan Chrome/Edge après fermeture.",
    "يمنع Delivery Optimization من استهلاك سرعة الرفع والقرص لمشاركة تحديثات Windows عبر الشبكة.":
        "Empêche Windows Update d'utiliser votre bande passante montante pour partager des mises à jour en P2P.",
    "يلغي عملية Memory Compression التي تستهلك المعالج؛ مفيد لتقليل التأخير عند توفر ذاكرة كافية.":
        "Désactive la compression mémoire Windows pour réduire l'usage CPU et la latence si la RAM suffit.",
    "مفيد إذا كانت الذاكرة المتاحة كافية؛ إذا كانت ذاكرتك تمتلئ دائماً 95%+ فأبقِ الضغط مفعلاً.":
        "Utile si vous avez assez de RAM ; laissez activé si votre RAM dépasse souvent 95%.",
    "يرفع أداء الألعاب المعتمدة على المعالج بنسبة 5%–15% على Windows 11 (معروف رسمياً من Microsoft).":
        "Augmente les performances en jeu de 5% à 15% sous Windows 11 (documenté par Microsoft).",
    "أمني: يوقف طبقة عزل النواة (HVCI) لصالح الأداء؛ يمكنك إعادته في أي وقت بضغطة تراجع.":
        "Note sécurité : désactive l'isolation du noyau (HVCI) pour gagner en FPS ; réversible en un clic.",
    "يضبط سياسة كفاءة الطاقة على 0 (أقصى تردد واستجابة لأنوية الأداء والكفاءة) ويثبّت حد التيربو عند 100%.":
        "Règle EPP sur 0 pour les cœurs P+E et maintient le Turbo Boost à 100%.",
    "يمنع المعالج من الدخول في حالات السكون اللحظي (C-States) لتثبيت التردد ومنع التقطيع الجزئي في الألعاب التنافسية.":
        "Désactive les états de veille CPU (C-States) pour stabiliser la fréquence et éliminer les micro-freezes.",
    "يرفع حرارة المعالج واستهلاك الطاقة أثناء الخمول لأنه يبقي الأنوية مستيقظة دائماً.":
        "Augmente la température et la consommation au repos car les cœurs restent éveillés en permanence.",
    "يبقي مسار PCI Express على الطاقة الكاملة لمنع أي تأخير إيقاظ على كرت الشاشة وأقراص NVMe.":
        "Maintient les lignes PCI Express à pleine puissance pour supprimer tout délai de réveil GPU/NVMe.",
    "يضبط DevicePriority = High لمقاطعات كرت الشاشة لتقليل تأخير الإطارات وزمن استجابة التعريف.":
        "Définit DevicePriority = High sur les interruptions GPU pour réduire la latence d'affichage.",
    "يخفض الحصة المحجوزة للخلفية إلى 0% ويفعّل AlwaysOn للألعاب لتقليل زمن الاستجابة.":
        "Réduit à 0% la part CPU réservée à l'arrière-plan et active AlwaysOn pour les jeux.",
    "يوسّع ذاكرة قفل صفحات I/O إلى 128 MB لتسريع التدفق بين الرامات والقرص والعتاد على الأجهزة ذات 16 GB+.":
        "Étend le tampon de verrouillage de pages E/S à 128 Mo pour accélérer les transferts sur PC 16 Go+.",
    "يضبط PERFBOOSTMODE=Aggressive ويضع سياسة التبريد على Active لدفع المراوح قبل خفض تردد المعالج.":
        "Active PERFBOOSTMODE=Aggressive et le refroidissement actif afin d'accélérer les ventilateurs avant tout throttling.",
    "يمنع Windows من إطفاء القرص أو إدخال NVMe في وضع السكون لتفادي تأخير القراءة والكتابة المفاجئ.":
        "Empêche Windows de mettre en veille les disques NVMe/SSD pour éviter les latences de réveil.",
    "يقلل كتابة ملفات التمهيد غير الضرورية على أقراص SSD السريعة ويحرر جزءاً من الذاكرة والقرص.":
        "Réduit les écritures Prefetch inutiles sur SSD/NVMe rapides et libère mémoire et disque.",
    "مفيد لأقراص SSD/NVMe؛ لا يُنصح بإيقافه إذا كان النظام يعمل من قرص HDD ميكانيكي بطيء.":
        "Recommandé pour SSD/NVMe ; déconseillé si Windows tourne sur un disque dur mécanique HDD.",
    "يفعّل Windows Scaling (Tcp1323Opts) وSACK ويرفع MaxUserPort ويقلل TimeWaitDelay لتدفق أسرع وثبات Ping.":
        "Active TCP Window Scaling (Tcp1323Opts) et SACK, augmente MaxUserPort et réduit TimeWaitDelay.",
    "يعطي أولوية فورية لمؤقت الساعات في النظام لتقليل التذبذب (Frametime Jitter) في الألعاب.":
        "Donne la priorité à l'horloge temps réel CMOS/RTC (IRQ8) pour stabiliser le frametime en jeu.",
    "يرفع مهلة TDR إلى 10 ثوانٍ لمنع إعادة تشغيل التعريف المفاجئة تحت أحمال الكسر الثقيلة.":
        "Porte le délai TDR GPU à 10 secondes afin d'éviter les réinitialisations intempestives du pilote.",
    "يدفع صعود التيربو فوراً للمستوى الأعلى (PERFINCPOL=3 IdealAggressive)، ويمنع الهبوط المفاجئ (PERFDECPOL=0)، ويفعّل حساسية زمن الاستجابة 100% وفك الأنوية P+E بالكامل (مهم جداً للمعالجات المقفولة مثل i5-13400F).":
        "Accélère instantanément la montée Turbo (PERFINCPOL=3), évite les chutes brutales (PERFDECPOL=0) et déparque tous les cœurs P+E.",
    "يمنع التطبيقات من استخدام معرّف إعلاني لتتبعك.":
        "Empêche les applications d'utiliser votre identifiant publicitaire Windows pour vous suivre.",
    "يمنع Microsoft من استخدام بيانات التشخيص لعرض نصائح وإعلانات مخصصة.":
        "Empêche Microsoft d'utiliser vos données de diagnostic pour afficher des publicités ciblées.",
    "يوقف الإعلانات في قائمة ابدأ والإعدادات وشاشة القفل، والتثبيت التلقائي للتطبيقات المقترحة.":
        "Désactive les publicités du menu Démarrer, Paramètres et écran de verrouillage ainsi que les apps suggérées.",
    "يجعل البحث في قائمة ابدأ محلياً فقط، فيصبح أسرع ولا يرسل ما تكتبه للإنترنت.":
        "Rend la recherche du menu Démarrer 100% locale — plus rapide et sans envoi à Bing.",
    "يوقف النوافذ التي تطلب رأيك في Windows.":
        "Désactive les fenêtres contextuelles demandant votre avis sur Windows.",
    "يمنع إرسال عينات مما تكتبه بلوحة المفاتيح أو القلم لتحسين التعرف.":
        "Empêche la collecte de données de frappe clavier et d'encre manuscrite.",
    "يضبط سياسة جمع البيانات على أقل مستوى تسمح به نسخة Windows.":
        "Règle la collecte de télémétrie Windows au niveau minimal autorisé.",
    "جهازك على إصدار Insider (build 26300)، وقد يطلب برنامج Insider بيانات تشخيص كاملة؛ هذا الخيار قد يوقف وصول التحديثات التجريبية.":
        "Remarque : les versions Windows Insider peuvent nécessiter les diagnostics complets pour recevoir les mises à jour bêta.",
    "يمنع Windows من حفظ ورفع سجل البرامج والملفات التي تفتحها.":
        "Empêche Windows d'enregistrer et d'envoyer l'historique de vos activités et fichiers ouverts.",
    "يزيل لوحة الأخبار والطقس، وهي تستهلك ذاكرة عبر Edge WebView2.":
        "Désactive le panneau Widgets/Actualités afin de libérer la RAM utilisée par Edge WebView2.",
    "يوقف مساعد Copilot المدمج وميزة Recall التي تلتقط صوراً للشاشة.":
        "Désactive les stratégies Windows Copilot intégrées et l'indexation IA Recall.",
    "تطبيق Copilot الحديث يمكن إلغاء تثبيته من الإعدادات إذا بقي ظاهراً.":
        "L'application Copilot autonome peut aussi être supprimée via le Désinstallateur si elle reste visible.",
    "لا يرسل Windows تقارير الأعطال إلى Microsoft.":
        "Empêche Windows d'envoyer des rapports de plantage à Microsoft.",
    "يعطّل مهام Windows الخلفية التي تجمع بيانات التوافق والاستخدام وتقارير الأخطاء تلقائياً.":
        "Désactive les tâches planifiées Windows de télémétrie, compatibilité et collecte CEIP.",
    "يمكن إعادة تفعيل كل هذه المهام بضغطة «تراجع».":
        "Toutes ces tâches peuvent être réactivées à tout moment en cliquant sur Annuler.",
    "يعطّل مهام DmClient وMapsUpdate التي تعمل دورياً في الخلفية.":
        "Désactive les tâches périodiques d'arrière-plan DmClient et MapsUpdate.",
    "تجمع بيانات الاستخدام وترسلها إلى Microsoft باستمرار.":
        "Collecte en continu les données d'utilisation et les envoie à Microsoft.",
    "خدمة مساعدة للقياس عن بعد، ولا يحتاجها المستخدم العادي.":
        "Service auxiliaire de télémétrie WAP Push, inutile pour un usage normal.",
    "لا يلزم إلا إذا كنت تستخدم تطبيق خرائط Windows بدون إنترنت.":
        "Utile uniquement si vous téléchargez des cartes hors ligne dans Cartes Windows.",
    "تخص أجهزة العرض في المحلات فقط.":
        "Réservé exclusivement aux PC de démonstration en magasin.",
    "غير مستخدمة على أغلب الأجهزة.":
        "Ancien service de télécopie Windows, inutilisé sur la quasi-totalité des PC.",
    "تحمّل البرامج مسبقاً في الذاكرة. على أقراص NVMe فائدتها قليلة، وقد تزيد ضغط الذاكرة.":
        "Précharge les apps en RAM. Peu utile sur NVMe rapide et peut augmenter l'activité disque/RAM.",
    "قد يصبح أول فتح لبعض البرامج أبطأ قليلاً.":
        "Le premier lancement de certains gros programmes peut être légèrement plus lent.",
    "تفهرس الملفات باستمرار وتستهلك القرص. إيقافها يقلل الحمل على القرص.":
        "Indexe vos fichiers en continu et sollicite le disque. La désactiver allège les E/S.",
    "سيصبح البحث في قائمة ابدأ ومستكشف الملفات وOutlook أبطأ بكثير.":
        "La recherche dans le menu Démarrer, l'Explorateur et Outlook sera nettement plus lente.",
    "عطّلها فقط إذا لم تكن لديك طابعة.":
        "Désactivez uniquement si vous n'utilisez aucune imprimante.",
    "لن تعمل الطباعة ولا «الطباعة إلى PDF» حتى تتراجع.":
        "L'impression et « Imprimer en PDF » ne fonctionneront plus jusqu'à annulation.",
    "خدمات تسجيل الدخول والحفظ لألعاب Xbox وGame Pass.":
        "Services de connexion et de sauvegarde cloud pour les jeux Xbox et Game Pass.",
    "لا تعطلها إذا كنت تلعب ألعاب Game Pass أو تستخدم يد Xbox.":
        "Ne pas désactiver si vous jouez sur Xbox/Game Pass ou utilisez une manette Xbox.",
    "تعطيلها يمنع التطبيقات من معرفة موقعك.":
        "Empêche les applications Windows d'accéder à votre position géographique.",
    "الطقس والخرائط و«العثور على جهازي» لن تحدد موقعك تلقائياً.":
        "Météo, Cartes et Localiser mon appareil ne détecteront plus automatiquement votre position.",

    # ---- Cleaner titles & descriptions ----
    "الملفات المؤقتة للمستخدم": "Fichiers temporaires utilisateur",
    "مجلد %TEMP% (الملفات الأقدم من يوم).": "Dossier %TEMP% (fichiers de plus de 24 h).",
    "ملفات Windows المؤقتة": "Fichiers temporaires Windows",
    r"C:\Windows\Temp (الأقدم من يوم).": r"C:\Windows\Temp (plus de 24 h).",
    "ملفات تحديثات Windows المحمّلة": "Cache Windows Update",
    "تحديثات مثبتة سابقاً، ويعيد Windows تحميل ما يحتاجه.": "Mises à jour déjà installées ; Windows retélécharge si besoin.",
    "ذاكرة تحسين التسليم (Delivery Optimization)": "Cache d'optimisation de livraison",
    "ملفات تحديثات تشاركها الأجهزة.": "Fichiers de mise à jour mis en cache pour le partage.",
    "ذاكرة الصور المصغرة": "Cache des miniatures",
    "يعيد Windows إنشاءها تلقائياً.": "Recréé automatiquement par Windows.",
    "ذاكرة الإنترنت المؤقتة (INetCache)": "Cache Internet Windows (INetCache)",
    "ملفات مؤقتة لمكونات الويب في Windows.": "Fichiers web temporaires des composants Windows.",
    "ذاكرة Microsoft Edge المؤقتة": "Cache Microsoft Edge",
    "لا يحذف كلمات المرور أو السجل أو الإشارات المرجعية.": "Ne supprime jamais vos mots de passe, historique ou favoris.",
    "ذاكرة Google Chrome المؤقتة": "Cache Google Chrome",
    "ذاكرة الظلال (DirectX / NVIDIA / AMD)": "Cache Shaders GPU (DirectX / NVIDIA / AMD)",
    "يعيد نظام الرسوميات بناءها عند الحاجة.": "Reconstruit automatiquement par le pilote graphique.",
    "ملفات الأعطال وتقارير الأخطاء": "Vidages mémoire & Rapports d'erreurs",
    "تقارير الأعطال القديمة (Crash Dumps / WER).": "Anciens fichiers Crash Dumps et rapports WER.",
    "سجلات Windows القديمة": "Anciens journaux CBS/DISM",
    "سجلات CBS/DISM الأقدم من أسبوع.": "Journaux CBS/DISM de plus de 7 jours.",
    "سجلات Gradle": "Journaux Gradle",
    "ملفات سجل خوادم Gradle (لا يحذف ذاكرة المكتبات).": "Journaux .out.log Gradle (conserve le cache des dépendances).",
    "سلة المحذوفات": "Corbeille",
    "يفرغ سلة المحذوفات على كل الأقراص نهائياً.": "Vide définitivement la Corbeille sur tous les disques.",

    # ---- Debloater apps (titles & descriptions) ----
    "أخبار Microsoft (Bing News)": "Microsoft Actualités (Bing News)",
    "تطبيق الأخبار الافتراضي.": "Application d'actualités préinstallée.",
    "الطقس (Bing Weather)": "Météo Microsoft (Bing Weather)",
    "تطبيق الطقس الافتراضي.": "Application météo préinstallée.",
    "بحث Bing": "Recherche Bing",
    "مكون بحث Bing الإضافي.": "Extension de recherche Web Bing.",
    "محرر فيديو سحابي مثبت مسبقاً.": "Éditeur vidéo cloud préinstallé.",
    "ألعاب Solitaire": "Microsoft Solitaire Collection",
    "مجموعة ألعاب الورق المثبتة مسبقاً.": "Collection de jeux de cartes préinstallée.",
    "مركز الملاحظات (Feedback Hub)": "Hub de commentaires",
    "تطبيق إرسال الملاحظات لـ Microsoft.": "Application d'envoi de retours à Microsoft.",
    "الحصول على مساعدة (Get Help)": "Obtenir de l'aide (Get Help)",
    "تطبيق الدعم التلقائي.": "Assistant de support automatisé Microsoft.",
    "النصائح (Tips / Get Started)": "Astuces Windows (Prise en main)",
    "جولة تعليمية لنظام Windows.": "Guide de découverte de Windows.",
    "الخرائط (Maps)": "Cartes Windows",
    "تطبيق خرائط Windows.": "Application Cartes intégrée à Windows.",
    "الأشخاص (People)": "Contacts (People)",
    "جهات الاتصال القديمة.": "Ancienne application Contacts Windows.",
    "أداة أتمتة مكتبية من Microsoft.": "Outil d'automatisation de bureau Microsoft.",
    "المساعدة السريعة (Quick Assist)": "Assistance rapide (Quick Assist)",
    "أداة دعم عن بعد من Microsoft.": "Outil d'assistance à distance Microsoft.",
    "تطبيق Microsoft 365 (Office Hub)": "Microsoft 365 (Office Hub)",
    "اختصار ترويجي لحزمة Office السحابية.": "Raccourci promotionnel vers Office cloud.",
    "المساعد الصوتي القديم.": "Ancien assistant vocal Cortana.",
    "تطبيق قوائم المهام.": "Application de listes de tâches.",
    "الأفلام والتلفاز": "Films et TV",
    "مشغل الفيديو القديم.": "Ancien lecteur vidéo Windows.",
    "مشغل الوسائط (Groove / Media Player)": "Lecteur multimédia (Groove / Media Player)",
    "لا تزله إذا كنت تستخدم مشغل Windows الافتراضي.": "Conservez-le si vous utilisez le lecteur par défaut Windows.",
    "رابط الهاتف (Phone Link)": "Mobile connecté (Phone Link)",
    "يربط هاتف Android بالحاسوب؛ أزله إن لم تستخدمه.": "Relie votre téléphone au PC ; supprimez si inutilisé.",
    "تطبيق Copilot": "Application Copilot",
    "مساعد Microsoft الذكي المثبت كتطبيق.": "Application autonome de l'assistant IA Microsoft Copilot.",
    "لوحة مطورين إضافية من Microsoft.": "Tableau de bord développeur optionnel Microsoft.",
    "Outlook الجديد": "Nouvel Outlook pour Windows",
    "عميل بريد الويب الجديد من Microsoft.": "Nouveau client de messagerie web Outlook.",
    "Microsoft Teams (النسخة المنزلية)": "Microsoft Teams (Personnel)",
    "تطبيق المحادثة المدمج في Windows 11.": "Client de chat intégré à Windows 11.",
    "تطبيق Xbox القديم": "Ancienne app Xbox",
    "أزله فقط إن لم تلعب ألعاب Xbox/Game Pass.": "Supprimez uniquement si vous ne jouez pas sur Xbox/Game Pass.",
    "تطبيق Xbox": "Application Xbox (Game Pass)",
    "تطبيق Xbox Game Pass — لا تزله إذا كنت تستخدم Game Pass.": "Lanceur Xbox Game Pass — conservez si vous utilisez Game Pass.",
    "شريط ألعاب Xbox (Game Bar)": "Xbox Game Bar",
    "لا تزله إذا كنت تستخدم اختصار Win+G.": "Conservez-le si vous utilisez le raccourci Win+G.",
    "مسجل الصوت": "Enregistreur vocal",
    "تطبيق تسجيل الصوت الافتراضي.": "Enregistreur audio intégré à Windows.",
    "الملاحظات الملصقة (Sticky Notes)": "Pense-bêtes (Sticky Notes)",
    "تطبيق الملاحظات الصغيرة على سطح المكتب.": "Application de notes adhésives sur le Bureau.",

    # ---- Processes, Startup, Focus, DNS, Disk ----
    "Java / Gradle / إضافات المحرر": "Java / Gradle / Extensions IDE",
    "إغلاقها يوقف ميزات Java في المحرر وبناء Gradle حتى تعيد فتحها.":
        "Fermer arrête les fonctions Java de l'IDE et les démons Gradle jusqu'à réouverture.",
    "يوقف التحميلات الجارية.": "Arrête les téléchargements torrent en cours.",
    "يوقف المزامنة حتى تعيد تشغيل OneDrive أو تعيد تشغيل الجهاز.":
        "Met la synchronisation en pause jusqu'au redémarrage de OneDrive ou du PC.",
    "يغلق Steam.": "Ferme le client Steam et ses services.",
    "تستخدمه برامج كثيرة لعرض واجهاتها؛ إغلاقه قد يغلق تلك الواجهات.":
        "Utilisé par de nombreuses apps pour leur interface ; fermer peut fermer ces vues.",
    "Android Studio / المحاكي": "Android Studio / Émulateur",
    "احفظ عملك قبل الإغلاق.": "Enregistrez votre travail avant de fermer.",
    "خادم Gradle (بناء مشاريع Android/Java)": "Démon Gradle (compilation Android/Java)",
    "خادم Kotlin": "Démon Kotlin",
    "خادم لغة Java (إضافة المحرر)": "Serveur de langage Java (IDE)",
    "Java من Android Studio": "Java d'Android Studio",
    "المستخدم الحالي": "Utilisateur actuel",
    "كل المستخدمين": "Tous les utilisateurs",
    "كل المستخدمين (32-bit)": "Tous les utilisateurs (32 bits)",
    "مجلد بدء التشغيل": "Dossier Démarrage",
    "مجلد بدء التشغيل (الكل)": "Dossier Démarrage (Tous)",
    "منخفض جداً": "Très basse",
    "أقل من العادي": "Inférieure à la normale",
    "عادي": "Normale",
    "فوق العادي": "Supérieure à la normale",
    "عالي": "Haute",
    "عالي (موصى به)": "Haute (Recommandée)",
    "الوقت الحقيقي": "Temps réel",
    "الوقت الحقيقي (للمحترفين)": "Temps réel (Pro)",
    "Cloudflare (الأسرع والأكثر خصوصية)": "Cloudflare (Plus rapide & privé)",
    "Google DNS (سريع ومستقر)": "Google DNS (Rapide & fiable)",
    "Quad9 (حماية من المواقع الضارة)": "Quad9 (Protection anti-malware)",
    "AdGuard DNS (يحجب الإعلانات)": "AdGuard DNS (Blocage pub)",
    "تلقائي من الراوتر (DHCP الافتراضي)": "Automatique via routeur (DHCP)",
    "تلقائي (DHCP)": "Automatique (DHCP)",
    "فيديو": "Vidéos",
    "أرشيف ومضغوط": "Archives & Compressés",
    "برامج وأنظمة (ISO/EXE/APK)": "Programmes & Images (ISO/EXE/APK)",
    "صور وتصميم": "Images & Design",
    "صوتيات": "Audio",
    "مستندات وكتب": "Documents & Livres",
    "أخرى": "Autres",
    "(ملفات مباشرة في المجلد)": "(Fichiers directs dans le dossier)",

    # ---- Grades, Status, Power Plans, Battery, Errors & Logs ----
    "ممتاز": "Excellent",
    "جيد جداً": "Très bien",
    "متوسط — يحتاج تحسين": "Moyen — à optimiser",
    "ضعيف — يحتاج تسريع": "Faible — boost requis",
    "مساحة الأقراص": "Espace disque",
    "نظافة الملفات المؤقتة": "Fichiers temporaires",
    "بدء التشغيل والطاقة": "Démarrage & Énergie",
    "التحسين واستقرار النظام": "Optimisation & Stabilité",
    "غير مفعّلة": "Non planifiée",
    "لم تعمل بعد": "Jamais exécutée",
    "جيد": "Bon",
    "قد يكون XMP غير مفعّل في BIOS": "XMP peut être désactivé dans le BIOS",
    "السرعة الأساسية (تحقق من XMP/EXPO)": "Fréquence de base (vérifiez XMP/EXPO)",
    "يعمل على البطارية": "Sur batterie",
    "موصول بالشاحن": "Branché sur secteur",
    "مشحونة بالكامل": "Complètement chargée",
    "جاري الشحن": "En charge",
    "متصلة": "Connectée",
    "متوازن": "Équilibré",
    "Balanced": "Équilibré",
    "أداء عالٍ": "Performances élevées",
    "الأداء العالي": "Performances élevées",
    "High performance": "Performances élevées",
    "High Performance": "Performances élevées",
    "الأداء الفائق": "Performances ultimes",
    "Ultimate Performance": "Performances ultimes",
    "توفير الطاقة": "Économie d'énergie",
    "Power saver": "Économie d'énergie",
    "Power Saver": "Économie d'énergie",
    "لا توجد مشاكل واضحة. النظام في حالة جيدة.": "Aucun problème détecté. Le système est en bonne santé.",
    "برنامج التورنت يعمل في الخلفية ويستهلك القرص والإنترنت. أوقفه أثناء النسخ أو الألعاب.":
        "Un client torrent tourne en arrière-plan et consomme disque et bande passante. Mettez-le en pause.",
    "هذا التعديل يحتاج تشغيل الأداة كمسؤول.": "Ce réglage nécessite les droits Administrateur.",
    "لا يوجد سجل تراجع لهذا التعديل.": "Aucun journal d'annulation pour ce réglage.",
    "التراجع يحتاج تشغيل الأداة كمسؤول.": "L'annulation nécessite les droits Administrateur.",
    "تعذر إنشاء خطة طاقة عالية الأداء.": "Impossible de créer un mode d'alimentation Performances élevées.",
    "لم يتم العثور على بطاقة شبكة نشطة.": "Aucune carte réseau active détectée.",
    "لم يتم العثور على بطاقة رسوميات PCI.": "Aucune carte graphique PCI détectée.",
    "التطبيق غير مثبت حالياً.": "Cette application n'est pas installée actuellement.",
    "فشلت إزالة التطبيق.": "Échec de la suppression de l'application.",
    "لم تتوفر نسخة محلية أو رابط متجر لاستعادة هذا التطبيق.": "Aucun paquet local ni lien Store disponible pour restaurer.",
    "هذا العنصر أساسي للحماية ولا يُنصح بتعطيله.": "Élément essentiel à la sécurité ; désactivation bloquée.",
    "تحتاج صلاحيات المسؤول لتعديل هذا العنصر.": "Droits Administrateur requis pour modifier cet élément.",
    "محمي: لا يمكن حذف مجلدات النظام من هذه الأداة.": "Protégé : impossible de supprimer les dossiers système.",
    "يحتاج تشغيل الأداة كمسؤول.": "Droits Administrateur requis.",
    "تشغيل TRIM للـ SSD يحتاج صلاحيات المسؤول.": "L'exécution du SSD TRIM nécessite les droits Administrateur.",
    "لم يتم العثور على أقسام SSD لتشغيل TRIM عليها.": "Aucun volume SSD détecté pour TRIM.",
    "تغيير DNS يحتاج تشغيل الأداة كمسؤول.": "Modifier le DNS nécessite les droits Administrateur.",
    "تحسين TCP يحتاج تشغيل الأداة كمسؤول.": "Optimiser TCP/IP nécessite les droits Administrateur.",
    "إعادة ضبط الشبكة تحتاج تشغيل الأداة كمسؤول.": "Réinitialiser le réseau nécessite les droits Administrateur.",
    "تفعيل جدول الصيانة التلقائية يحتاج تشغيل الأداة كمسؤول.": "Activer la maintenance planifiée nécessite les droits Administrateur.",
    "إلغاء جدول الصيانة يحتاج تشغيل الأداة كمسؤول.": "Désactiver la maintenance nécessite les droits Administrateur.",
    "فشل إنشاء مهمة الجدولة.": "Échec de création de la tâche planifiée.",
    "لا يوجد تركيز نشط حالياً.": "Aucune session Focus active à arrêter.",
    "التحكم المباشر بسرعة المراوح يتطلب تشغيل الأداة كمسؤول.": "Le contrôle direct des ventilateurs nécessite les droits Administrateur.",
    "تعذر ضبط مراوح كرت الشاشة عبر تعريف NVIDIA.": "Impossible de régler les ventilateurs via le pilote NVIDIA.",
    "لم يتمكن Windows من إنشاء تقرير البطارية (غالباً الجهاز مكتبي بدون بطارية).":
        "Impossible de générer le rapport de batterie (PC de bureau sans batterie).",
    "تم إنشاء نقطة الاستعادة بنجاح.": "Point de restauration système créé avec succès.",
    "لم تُنشأ نقطة جديدة: Windows يسمح بنقطة واحدة كل 24 ساعة، وتوجد نقطة حديثة يمكن استخدامها.":
        "Ignoré : Windows autorise un point toutes les 24 h et un point récent existe déjà.",
    "تم تفعيل حماية النظام على C:.": "Protection du système activée sur C:.",
    "ملف الإعدادات غير صالح.": "Fichier de profil JSON invalide.",
    "لم يتم تحديد مستودع GitHub بعد.": "Le dépôt GitHub n'est pas encore configuré.",
    "حجم التحديث يتجاوز الحد الأقصى المسموح.": "L'archive de mise à jour dépasse la limite autorisée.",
    "الأرشيف لا يحتوي على بنية PC Boost الصحيحة (main.py مفقود).": "Archive PC Boost invalide (main.py manquant).",
    "تمت استعادة التحكم التلقائي بالمراوح.": "Contrôle automatique des ventilateurs restauré.",
    "تم إلغاء التعزيز واستعادة الإعدادات الأصلية والمراوح التلقائية.": "Boost matériel désactivé ; réglages et ventilateurs Auto restaurés.",
    "تم تطبيق حزمة كسر الاستجابة والتعزيز الاحترافي (CPU / RAM / GPU / Fans).": "Boost matériel extrême activé (CPU / RAM / GPU / Ventilateurs).",
    "تمت إعادة تشغيل مستكشف الملفات.": "Explorateur Windows redémarré.",
    "لا توجد خوادم Gradle تعمل.": "Aucun démon Gradle actif.",
    "لم أجد OneDrive.exe.": "OneDrive.exe introuvable.",
    "تم إيقاف OneDrive مؤقتاً. شغّله مجدداً من زر «تشغيل OneDrive» أو بعد إعادة التشغيل.":
        "OneDrive mis en pause. Relancez-le via « Démarrer OneDrive » ou au redémarrage.",
    "تم تشغيل OneDrive.": "OneDrive démarré.",
    "تم إيقاف خدمة الفهرسة WSearch مؤقتاً.": "Indexation Windows Search (WSearch) mise en pause.",
    "تم إيقاف التشغيل التلقائي لـ PC Boost مع Windows.": "Démarrage automatique avec Windows désactivé.",
    "تم تفعيل التشغيل التلقائي الدائم بصلاحيات المسؤول (بدون رسائل UAC لاحقاً).":
        "Démarrage automatique élevé activé (sans invite UAC).",
    "تم تفعيل التشغيل التلقائي لـ PC Boost مع Windows.": "Démarrage automatique avec Windows activé.",
    "تم تفعيل التشغيل التلقائي في الوضع العادي (بدون نافذة UAC).": "Démarrage automatique standard activé.",
    "تم مسح ذاكرة DNS المؤقتة.": "Cache DNS vidé.",
    "تم تحسين إعدادات TCP/IP.": "Paramètres TCP/IP optimisés.",
    "تمت إعادة ضبط Winsock وTCP/IP. أعد تشغيل الجهاز لتفعيل التغيير بالكامل.":
        "Winsock et TCP/IP réinitialisés. Redémarrez le PC pour appliquer.",
    "تم إيقاف وحذف جدول الصيانة الأسبوعية التلقائية.": "Maintenance hebdomadaire désactivée.",
    "تم إنشاء نقطة استعادة للنظام.": "Point de restauration système créé.",
    "تم تفعيل حماية النظام على القرص C:.": "Protection système activée sur C:.",
    "جاري فحص صحة صورة النظام (DISM CheckHealth)...": "Exécution de DISM CheckHealth...",
    "انتهى DISM CheckHealth.": "DISM CheckHealth terminé.",
    "جاري إصلاح صورة النظام (DISM RestoreHealth) — قد يستغرق عدة دقائق...": "Exécution de DISM RestoreHealth (plusieurs minutes)...",
    "انتهى DISM RestoreHealth.": "DISM RestoreHealth terminé.",
    "جاري تنظيف مخزن مكونات Windows (WinSxS Cleanup)...": "Nettoyage des composants WinSxS...",
    "انتهى تنظيف مكونات Windows.": "Nettoyage WinSxS terminé.",
    "جاري فحص وإصلاح ملفات النظام (sfc /scannow) — قد يستغرق عدة دقائق...": "Exécution de SFC /scannow (plusieurs minutes)...",
    "انتهى فحص SFC.": "SFC /scannow terminé.",
    "جاري تطبيق تحديث PC Boost وإعادة التشغيل تلقائياً...": "Application de la mise à jour PC Boost et redémarrage...",
}

_FR_FOLDER_MAP = {"سطح المكتب": "Bureau", "المستندات": "Documents", "الصور": "Images"}
_FR_UNIT_MAP = {"يوم": "j", "ساعة": "h", "دقيقة": "min"}


def _fr_folders(s: str) -> str:
    for ar, fr in _FR_FOLDER_MAP.items():
        s = s.replace(ar, fr)
    return s.replace("، ", ", ")


def _fr_uptime(s: str) -> str:
    s = s.replace(" و ", " ")
    for ar, fr in _FR_UNIT_MAP.items():
        s = s.replace(f" {ar}", fr)
    return s


_PATTERNS: list[tuple[re.Pattern, object]] = [
    (re.compile(r"^الذاكرة شبه ممتلئة: المتاح (.+?) فقط من (.+?)\..*$"),
     r"Mémoire presque saturée : seulement \1 libre sur \2. Fermez les apps lourdes dans Processus."),
    (re.compile(r"^الذاكرة مرتفعة الاستخدام \((\d+)%\)\.?(.*)$"),
     r"Utilisation RAM élevée (\1%). Libérez la RAM ou fermez les applications inutilisées."),
    (re.compile(r"^القرص (.+?) ممتلئ تقريباً \(المتبقي (.+?)\)\..*$"),
     r"Le disque \1 est presque plein (\2 libres). Un disque plein ralentit les E/S."),
    (re.compile(r"^المساحة الحرة على (.+?) قليلة \((.+?)\)\.$"),
     r"Espace libre faible sur \1 (\2)."),
    (re.compile(r"^المجلدات التالية داخل OneDrive وتُزامن مع كل نسخ: (.+?)\..*$"),
     lambda m: f"Dossiers synchronisés OneDrive : {_fr_folders(m.group(1))}. Mettez en pause lors des gros transferts."),
    (re.compile(r"^خطة الطاقة الحالية «(.+?)»\..*$"),
     lambda m: f"Plan actif : « {translate(m.group(1))} ». Performances élevées recommandé pour PC de bureau."),
    (re.compile(r"^الملفات المؤقتة كبيرة \(حوالي (.+?) أو أكثر\)\..*$"),
     r"Fichiers temporaires volumineux (~\1). Nettoyez via Nettoyage."),
    (re.compile(r"^(\d+) عمليات java تستهلك (.+?)\..*$"),
     r"\1 processus Java utilisent \2. Arrêtez Gradle si inutilisé."),
    (re.compile(r"^(\d+) برامج تعمل مع بدء التشغيل\..*$"),
     r"\1 applications au démarrage. Désactivez les inutiles."),
    (re.compile(r"^الجهاز يعمل منذ (.+?) بدون إعادة تشغيل\..*$"),
     lambda m: f"Fonctionnement continu depuis {_fr_uptime(m.group(1))}. Un redémarrage libère la mémoire."),
    (re.compile(r"^↻ يتطلب إعادة تشغيل مستكشف الملفات$"), "↻ Redémarrage Explorer requis"),
    (re.compile(r"^↻ يتطلب تسجيل الخروج$"), "↻ Déconnexion requise"),
    (re.compile(r"^↻ يتطلب إعادة تشغيل الجهاز$"), "↻ Redémarrage PC requis"),
    # ---- Scheduler, backup, errors & live terminal log patterns ----
    (re.compile(r"^تمت جدولة الصيانة التلقائية كل (\S+) الساعة (\S+)\.$"),
     r"Maintenance hebdomadaire planifiée chaque \1 à \2."),
    (re.compile(r"^تم تفعيل الصيانة الأسبوعية التلقائية \((\S+) الساعة (\S+)\)\.$"),
     r"Maintenance hebdomadaire activée (\1 à \2)."),
    (re.compile(r"^تعذر إنشاء نقطة استعادة \(قد تكون حماية النظام معطلة على C:\)\. (.*)$"),
     r"Impossible de créer un point de restauration (protection C: peut-être désactivée). \1"),
    (re.compile(r"^فشل نقل العنصر إلى سلة المحذوفات \(رمز الخطأ (\d+)\)\.$"),
     r"Échec du déplacement vers la Corbeille (code \1)."),
    (re.compile(r"^لم يتم العثور على عمليات نشطة للتطبيق «(.+?)».*$"),
     r"Aucun processus actif trouvé pour « \1 » ou accès refusé."),
    (re.compile(r"^تم تطبيق: (.+?)(?: \((.+)\))?$"),
     lambda m: f"Appliqué : {translate(m.group(1))}" + (f" ({translate(m.group(2))})" if m.group(2) else "")),
    (re.compile(r"^تم التراجع عن: (.+)$"), lambda m: f"Annulé : {translate(m.group(1))}"),
    (re.compile(r"^تم تفعيل (.+?)\.$"), lambda m: f"Activé : {translate(m.group(1))}."),
    (re.compile(r"^تم إلغاء «(.+?)» واستعادة الحالة السابقة\.$"),
     lambda m: f"« {translate(m.group(1))} » annulé et état précédent restauré."),
    (re.compile(r"^تنظيف «(.+?)»: تم تحرير (.+?) \((\d+) ملف(.*)\)\.$"),
     lambda m: f"Nettoyé « {translate(m.group(1))} » : {m.group(2)} libérés ({m.group(3)} fichiers)."),
    (re.compile(r"^تم تفريغ سلة المحذوفات \((.+?)\)\.$"), r"Corbeille vidée (\1)."),
    (re.compile(r"^تم مسح ذاكرة تحسين التسليم \((.+?)\)\.$"), r"Cache d'optimisation de livraison vidé (\1)."),
    (re.compile(r"^تخطي «(.+?)»: يحتاج صلاحيات المسؤول\.$"),
     lambda m: f"Ignoré « {translate(m.group(1))} » : droits Administrateur requis."),
    (re.compile(r"^تم إغلاق (\d+) عملية\.(.*)$"), r"\1 processus fermé(s)."),
    (re.compile(r"^تفعيل بدء التشغيل: (.+)$"), r"Démarrage activé : \1"),
    (re.compile(r"^تعطيل بدء التشغيل: (.+)$"), r"Démarrage désactivé : \1"),
    (re.compile(r"^تحليل المساحة \((.+?)\): (.+?) في ([\d,]+) ملف \(([\d.]+) ث\)\.$"),
     r"Analyse disque (\1) : \2 sur \3 fichiers (\4s)."),
    (re.compile(r"^تم النقل إلى سلة المحذوفات: (.+)$"), r"Déplacé vers la Corbeille : \1"),
    (re.compile(r"^تم ضبط DNS على: (.+)$"), lambda m: f"DNS défini sur : {translate(m.group(1))}"),
    (re.compile(r"^جاري تشغيل TRIM للقرص (.+?)\.\.\.$"), r"Exécution SSD TRIM sur \1..."),
    (re.compile(r"^اكتمل TRIM للأقراص: (.+)\.$"), r"SSD TRIM terminé pour : \1."),
    (re.compile(r"^تمت إزالة التطبيق: (.+)$"), lambda m: f"Application supprimée : {translate(m.group(1))}"),
    (re.compile(r"^تمت استعادة التطبيق من الملفات المحلية: (.+)$"), lambda m: f"Application restaurée : {translate(m.group(1))}"),
    (re.compile(r"^تم فتح صفحة «(.+?)» في متجر Microsoft.*$"), lambda m: f"Ouverture de « {translate(m.group(1))} » dans le Microsoft Store."),
    (re.compile(r"^تم حفظ نسخة احتياطية من (\d+) مفتاح ريجستري في: (.+)$"), r"\1 clé(s) registre sauvegardée(s) dans : \2"),
    (re.compile(r"^تم تصدير تقرير فحص النظام إلى: (.+)$"), r"Rapport HTML exporté vers : \1"),
    (re.compile(r"^تم تحرير (.+?) من الذاكرة.*$"), r"\1 de RAM libérés."),
    (re.compile(r"^اختبار السرعة \((.+?)\): كتابة (.+?) • قراءة (.+?) • ملفات صغيرة (.+?)/ث • معالج (.+)$"),
     r"Test (\1) : Écriture \2 • Lecture \3 • Petits \4/s • CPU \5"),
    (re.compile(r"^تم تفعيل تركيز الطاقة على «(.+?)»:.*$"), r"Mode Focus activé sur « \1 »."),
    (re.compile(r"^تم إيقاف تركيز الطاقة عن «(.+?)».*$"), r"Mode Focus arrêté pour « \1 » ; processus restaurés."),
    (re.compile(r"^تمت إضافة «(.+?)» إلى مفضلة التركيز التلقائي\.$"), r"« \1 » ajouté à la liste Auto-Focus."),
    (re.compile(r"^تمت إزالة «(.+?)» من مفضلة التركيز التلقائي\.$"), r"« \1 » retiré de la liste Auto-Focus."),
    (re.compile(r"^تم تحميل وفحص التحديث بنجاح \((.+?) build (\d+)\)\.$"),
     r"Mise à jour téléchargée et vérifiée (\1 build \2)."),
    (re.compile(r"^فحص تحديثات GitHub \((.+?)\): الحالي (.+?)، الأحدث (.+?)\.$"),
     r"Vérification GitHub (\1) : actuelle \2, dernière \3."),
    (re.compile(r"^تعذر قراءة ملف التحديث من GitHub \((\d+)\)\.$"), r"Impossible de lire le manifeste GitHub (HTTP \1)."),
    (re.compile(r"^لم يتم العثور على المستودع أو الفرع \((.+?)\)\.$"), r"Dépôt ou branche introuvable (\1)."),
    (re.compile(r"^خطأ من GitHub API \((\d+)\)\.$"), r"Erreur API GitHub (HTTP \1)."),
    (re.compile(r"^تعذر الاتصال بـ GitHub: (.*)$"), r"Impossible de joindre GitHub : \1"),
    (re.compile(r"^\[الصيانة التلقائية\] تم تحرير (.+?)( \+ .*)?$"),
     lambda m: f"[Maintenance auto] {m.group(1)} libérés" + (" + SSD TRIM terminé." if m.group(2) else ".")),
    (re.compile(r"^تم تفعيل التبريد الأقصى \((.+)\)\.$"), r"Refroidissement Max activé (\1)."),
    (re.compile(r"^تمت إعادة تشغيل الخدمة (.+?)\.$"), r"Service \1 redémarré."),
    (re.compile(r"^\[تحديث الإقلاع\] (.*)$"), r"[MàJ démarrage] \1"),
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
    return i18n_en.translate(text)
