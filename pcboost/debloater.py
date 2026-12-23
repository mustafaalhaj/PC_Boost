"""Safe Windows 11 App Debloater: list, remove (for current user) and restore preinstalled UWP apps.

Only curated non-essential apps are shown. Store, Defender, WebView2, frameworks,
Calculator, Photos, Notepad, Paint, Terminal and system shells are never listed.
"""
from __future__ import annotations

from dataclasses import dataclass

from . import util


@dataclass
class AppSpec:
    pkg: str          # exact Name or prefix of AppxPackage
    title: str
    desc: str
    level: str        # "safe" | "caution"
    store_id: str = ""


CATALOG: list[AppSpec] = [
    AppSpec("Microsoft.BingNews", "أخبار Microsoft (Bing News)", "تطبيق الأخبار الافتراضي.", "safe", "9WZDNCRFHVFW"),
    AppSpec("Microsoft.BingWeather", "الطقس (Bing Weather)", "تطبيق الطقس الافتراضي.", "safe", "9WZDNCRFJ3Q2"),
    AppSpec("Microsoft.BingSearch", "بحث Bing", "مكون بحث Bing الإضافي.", "safe"),
    AppSpec("Clipchamp.Clipchamp", "Clipchamp", "محرر فيديو سحابي مثبت مسبقاً.", "safe", "9P1J8S7CCWWT"),
    AppSpec("Microsoft.MicrosoftSolitaireCollection", "ألعاب Solitaire", "مجموعة ألعاب الورق المثبتة مسبقاً.", "safe", "9WZDNCRFHWD2"),
    AppSpec("Microsoft.WindowsFeedbackHub", "مركز الملاحظات (Feedback Hub)", "تطبيق إرسال الملاحظات لـ Microsoft.", "safe", "9NBLGGH4R32N"),
    AppSpec("Microsoft.GetHelp", "الحصول على مساعدة (Get Help)", "تطبيق الدعم التلقائي.", "safe", "9PKDZBMV1H3T"),
    AppSpec("Microsoft.Getstarted", "النصائح (Tips / Get Started)", "جولة تعليمية لنظام Windows.", "safe", "9WZDNCRDTBJJ"),
    AppSpec("Microsoft.WindowsMaps", "الخرائط (Maps)", "تطبيق خرائط Windows.", "safe", "9WZDNCRDTBVB"),
    AppSpec("Microsoft.People", "الأشخاص (People)", "جهات الاتصال القديمة.", "safe"),
    AppSpec("Microsoft.PowerAutomateDesktop", "Power Automate", "أداة أتمتة مكتبية من Microsoft.", "safe", "9NFTCH6J7FHV"),
    AppSpec("MicrosoftCorporationII.QuickAssist", "المساعدة السريعة (Quick Assist)", "أداة دعم عن بعد من Microsoft.", "safe", "9P7BP5VNWKX5"),
    AppSpec("Microsoft.MicrosoftOfficeHub", "تطبيق Microsoft 365 (Office Hub)", "اختصار ترويجي لحزمة Office السحابية.", "safe", "9WZDNCRD29V9"),
    AppSpec("Microsoft.549981C3F5F10", "Cortana", "المساعد الصوتي القديم.", "safe"),
    AppSpec("Microsoft.Todos", "Microsoft To Do", "تطبيق قوائم المهام.", "safe", "9NBLGGH5R558"),
    AppSpec("Microsoft.ZuneVideo", "الأفلام والتلفاز", "مشغل الفيديو القديم.", "safe", "9WZDNCRFJ3P2"),
    AppSpec("Microsoft.ZuneMusic", "مشغل الوسائط (Groove / Media Player)", "لا تزله إذا كنت تستخدم مشغل Windows الافتراضي.", "caution", "9WZDNCRFJ3PT"),
    AppSpec("Microsoft.YourPhone", "رابط الهاتف (Phone Link)", "يربط هاتف Android بالحاسوب؛ أزله إن لم تستخدمه.", "caution", "9NMPJ99VJBWV"),
    AppSpec("Microsoft.Copilot", "تطبيق Copilot", "مساعد Microsoft الذكي المثبت كتطبيق.", "safe", "9NHT9RB2F4HD"),
    AppSpec("Microsoft.Windows.DevHome", "Dev Home", "لوحة مطورين إضافية من Microsoft.", "safe", "9N8MHTPHNGVV"),
    AppSpec("Microsoft.OutlookForWindows", "Outlook الجديد", "عميل بريد الويب الجديد من Microsoft.", "caution", "9NRX63209R7B"),
    AppSpec("MSTeams", "Microsoft Teams (النسخة المنزلية)", "تطبيق المحادثة المدمج في Windows 11.", "caution", "XP8BT8DW290MPQ"),
    AppSpec("Microsoft.XboxApp", "تطبيق Xbox القديم", "أزله فقط إن لم تلعب ألعاب Xbox/Game Pass.", "caution"),
    AppSpec("Microsoft.GamingApp", "تطبيق Xbox", "تطبيق Xbox Game Pass — لا تزله إذا كنت تستخدم Game Pass.", "caution", "9MV0B5HZVK9Z"),
    AppSpec("Microsoft.XboxGamingOverlay", "شريط ألعاب Xbox (Game Bar)", "لا تزله إذا كنت تستخدم اختصار Win+G.", "caution", "9NZKPSTSNW4P"),
    AppSpec("Microsoft.WindowsSoundRecorder", "مسجل الصوت", "تطبيق تسجيل الصوت الافتراضي.", "caution", "9WZDNCRFHWKN"),
    AppSpec("Microsoft.MicrosoftStickyNotes", "الملاحظات الملصقة (Sticky Notes)", "تطبيق الملاحظات الصغيرة على سطح المكتب.", "caution", "9NBLGGH4QGHW"),
]


def scan_installed() -> list[dict]:
    rows = util.ps_json("Get-AppxPackage | Select-Object Name,PackageFullName,Version")
    by_name = {r.get("Name", "").lower(): r for r in rows if r.get("Name")}
    out = []
    for spec in CATALOG:
        hit = by_name.get(spec.pkg.lower())
        out.append({
            "pkg": spec.pkg,
            "title": spec.title,
            "desc": spec.desc,
            "level": spec.level,
            "store_id": spec.store_id,
            "installed": hit is not None,
            "full_name": hit.get("PackageFullName", "") if hit else "",
            "version": hit.get("Version", "") if hit else "",
        })
    return out


def remove_app(item: dict) -> None:
    full = item.get("full_name")
    if not full:
        raise ValueError("التطبيق غير مثبت حالياً.")
    safe_full = full.replace("'", "")
    r = util.run_ps(f"Remove-AppxPackage -Package '{safe_full}' -ErrorAction Stop", timeout=180)
    if not r.ok:
        raise RuntimeError(r.text or "فشلت إزالة التطبيق.")
    util.info(f"تمت إزالة التطبيق: {item['title']}")


def restore_app(item: dict) -> str:
    """Try to re-register from the local WindowsApps folder; otherwise return Store URL."""
    pkg = item["pkg"].replace("'", "")
    script = (
        f"$p = Get-AppxPackage -AllUsers -Name '{pkg}' -ErrorAction SilentlyContinue | Select-Object -First 1; "
        "if ($p -and (Test-Path ($p.InstallLocation + '\\AppxManifest.xml'))) { "
        "  Add-AppxPackage -DisableDevelopmentMode -Register ($p.InstallLocation + '\\AppxManifest.xml') -ErrorAction Stop; "
        "  'LOCAL_OK' "
        "} else { 'STORE' }"
    )
    r = util.run_ps(script, timeout=180)
    if r.out.strip() == "LOCAL_OK":
        util.info(f"تمت استعادة التطبيق من الملفات المحلية: {item['title']}")
        return "local"
    if item.get("store_id"):
        url = f"ms-windows-store://pdp/?ProductId={item['store_id']}"
        util.run(["cmd.exe", "/c", "start", "", url], timeout=10)
        util.info(f"تم فتح صفحة «{item['title']}» في متجر Microsoft لإعادة تثبيته.")
        return "store"
    raise RuntimeError("لم تتوفر نسخة محلية أو رابط متجر لاستعادة هذا التطبيق.")
