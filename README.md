# منبه الذاكرين — نسخة لينكس | Athkar Reminder (Thaker) — Linux Port

## بالعربية

هذا المستودع يحتوي على **نقلٍ أصليّ لنظام لينكس (كوبونتو/KDE)** لتطبيق ويندوز القديم
**«منبه الذاكرين» (Thaker)** المكتوب بلغة دلفي عام 2001، وهو برنامج يعمل في علبة
النظام ويذكّرك دورياً بالأذكار مع تشغيل التسجيل الصوتي الأصلي لكل ذكر.

تمّ **الهندسة العكسية** للمثبّت والتطبيق الأصليين (انظر
[`docs/PORTING.md`](docs/PORTING.md) و[`azkar-reminder/RE_NOTES.md`](azkar-reminder/RE_NOTES.md))،
واستُخرجت **التسجيلات الصوتية الأصلية الثلاثة والعشرون بايت-ببايت** من أرشيف
`Mydata.BNC` وهي محفوظة هنا كما هي.

**المحتويات:**
- `azkar-reminder/` — التطبيق الجديد (PySide6): علبة نظام، إشعار دوري + الصوت الأصلي،
  فترة قابلة للضبط (1–99 دقيقة)، عدّاد، حفظ الإعدادات، تشغيل تلقائي عند الدخول.
- `original/installer/` — ملفات التوزيع الأصلية (Setup.exe وSetup/Data.iyz/.idx).
- `original/extracted/` — الملفات الأصلية بعد فكّها (Thaker.exe وMydata.bnc وConfig.dat
  وsetup.iss والوثائق).
- `extract_iyz.py` — أداة فكّ أرشيف المثبّت الأصلي (XOR بمفتاح دوّار + zlib).
- `docs/PORTING.md` — دليل كامل لإعادة النقل إلى أي نظام آخر (الصيغ، الخوارزميات،
  العناوين، خريطة مطابقة الصوت للنص، والأخطاء الشائعة).
- `docs/dfm/` — واجهات دلفي الأصلية بعد تحليلها.
- `re/evidence_bundle.json` — أدلة الهندسة العكسية الكاملة.

**التشغيل السريع:**
```bash
cd azkar-reminder
./run.sh        # تشغيل الآن (يعمل في علبة النظام)
./install.sh    # إضافة لقائمة التطبيقات + تشغيل تلقائي (بدون صلاحيات root)
```
المتطلبات: Python 3 مع PySide6، ومشغّل صوت `paplay` أو `aplay`.

**ملاحظة مهمة:** ترتيب التسجيلات في الملف الأصلي مُزاح بمقدار واحد عن ترتيب النصوص؛
الدليل يشرح الخريطة الصحيحة (`n -> (n-2) mod 23`) وقد طُبّقت هنا.

---

## In English

This repository contains a **native Linux (Kubuntu/KDE) port** of the 2001 Delphi
Windows application **"منبه الذاكرين" (Thaker)** — a system-tray reminder that
periodically shows an Islamic remembrance (dhikr) and plays its original recorded
recitation.

The original installer and application were **reverse-engineered** (see
[`docs/PORTING.md`](docs/PORTING.md) and
[`azkar-reminder/RE_NOTES.md`](azkar-reminder/RE_NOTES.md)); the **23 original
recitations were extracted byte-for-byte** from the `Mydata.BNC` archive and are
preserved unchanged.

**Contents:**
- `azkar-reminder/` — the new app (PySide6): tray icon, periodic notification +
  original audio, adjustable interval (1–99 min), counter, persisted settings,
  login autostart.
- `original/installer/` — the original distribution (Setup.exe, Setup/Data `.iyz`/`.idx`).
- `original/extracted/` — the decoded original files (Thaker.exe, Mydata.bnc,
  Config.dat, setup.iss, documentation).
- `extract_iyz.py` — standalone extractor for the original installer archive
  (rolling-key XOR + zlib).
- `docs/PORTING.md` — a complete guide to re-porting to any platform: formats,
  algorithms, handler addresses, the audio↔text mapping, and pitfalls.
- `docs/dfm/` — parsed original Delphi form resources.
- `re/evidence_bundle.json` — the full reverse-engineering evidence ledger.

**Quick start:**
```bash
cd azkar-reminder
./run.sh        # run now (tray app)
./install.sh    # menu entry + autostart (no root)
```
Requires Python 3 + PySide6 and `paplay`/`aplay`. Full usage:
[`azkar-reminder/README.md`](azkar-reminder/README.md).

**Important:** the original audio bank order is rotated by one relative to the
text list; the guide documents the correct mapping (`n -> (n-2) mod 23`), which is
applied here.

## Re-extracting the originals / إعادة فكّ الملفات الأصلية

```bash
python3 extract_iyz.py original/installer ./out
```
Reproduces `Thaker.exe`, `Mydata.bnc`, `Config.dat`, `setup.iss`, etc., with exact
size verification.

## الترخيص | License

**بالعربية:** الكود الجديد والوثائق مرخّصة تحت **0BSD (Zero-Clause BSD)** — أكثر
التراخيص تحرراً والمعتمدة من OSI: استخدام ونسخ وتعديل وتوزيع لأي غرض **بدون أي
شروط** (ولا حتى نسب العمل). الملفات الأصلية في `original/` عملٌ لمؤلفها الأصلي
(2001) ولا يشملها هذا الترخيص؛ وهي برنامج مجاني كان مؤلفه يشجع على نشره مجاناً.
التفاصيل في [`LICENSING.md`](LICENSING.md).

**In English:** the new code and docs are under **0BSD (Zero-Clause BSD)** — the
most permissive OSI-approved license: use, copy, modify, distribute for any
purpose with **no conditions** (not even attribution). The original files in
`original/` are the original author's (2001) freeware, not covered by this grant;
their author encouraged free sharing. Details: [`LICENSING.md`](LICENSING.md).