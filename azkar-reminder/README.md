# منبه الذاكرين — Athkar Reminder (Linux port)

## بالعربية (ملخص)

تطبيق لينكس أصلي (PySide6 / KDE يعمل في علبة النظام ويذكّرك دورياً بالأذكار مع
التسجيل الصوتي الأصلي. الفترة قابلة للضبط (1–99 دقيقة، الافتراضي 10)، والإشعار هو
وسيلة التذكير الأساسية على Wayland، مع نافذة إضافية اختيارية. الإعدادات تُحفظ في
`~/.config/azkar-reminder/config.json`، ويوجد زر «اختبار الصوت» في لوحة البرنامج.
التثبيت: `./install.sh` (قائمة تطبيقات + تشغيل تلقائي). التشغيل: `./run.sh`.

## In English

A native **Kubuntu/Linux** port of the 2001 Windows Delphi application
**"منبه الذاكرين" (Thaker)** — a background reminder that periodically shows an
Islamic remembrance (dhikr) and plays its recorded recitation.

The original installer and application were reverse-engineered (see
[`RE_NOTES.md`](RE_NOTES.md)); the **23 original audio recitations were extracted
byte-for-byte** from the installer's data archive and are preserved here.

![icon](data/icon.png)

## Features (matching the original)

- Lives in the **system tray** (KDE Plasma / Wayland friendly).
- Every **N minutes** (adjustable **1–99**, default 10) shows a **KDE desktop
  notification** with one of the **23 azkar** and plays its **original
  recitation**. The notification is the primary reminder because it is always
  visible on Wayland (a custom stay-on-top window is not guaranteed there).
- An optional extra center window can be re-enabled in Settings
  ("إظهار نافذة إضافية في وسط الشاشة"); it is **off by default**.
- Settings includes a **"اختبار الصوت" (test sound)** button; audio failures are
  logged to `~/.config/azkar-reminder/audio.log`.
- Tray menu: **تشغيل/Enable**, **لوحة البرنامج/Settings**, **تذكير الآن/Remind now**,
  **عن البرنامج/About**, **إنهاء/Exit**.
- Remembers the interval, enabled state, sound preference and a running counter
  between sessions.
- **Autostart** at login (like the original's Startup shortcut).
- Optional English meaning under each dhikr.

## Requirements

- Python 3 with **PySide6** (`sudo apt install python3-pyside6` on Kubuntu).
- An audio player: `paplay` (PipeWire/PulseAudio, default on Kubuntu) or `aplay`.
- An Arabic font (e.g. `fonts-noto-core` / Noto Naskh Arabic) for best rendering.

## Quick start (run from this folder)

```bash
./run.sh
```

It starts in the tray. Use the tray icon's menu to change the interval, enable/
disable, or trigger a reminder immediately.

## Install (menu entry + autostart, no root)

```bash
./install.sh
```

This copies the app to `~/.local/share/azkar-reminder`, adds an application-menu
entry, and an autostart entry. Launch it from your menu ("Athkar Reminder") or:

```bash
~/.local/share/azkar-reminder/run.sh
```

Uninstall:

```bash
./install.sh --uninstall
```

## Configuration

Stored at `~/.config/azkar-reminder/config.json`:

| key                | meaning                              | default |
|--------------------|--------------------------------------|---------|
| `enabled`          | reminder on/off                      | `true`  |
| `interval_minutes` | minutes between reminders (1–99)     | `10`    |
| `sound`            | play the recitation                  | `true`  |
| `show_meaning`     | show the English meaning             | `true`  |
| `index`            | next azkar (cycles in order)         | `0`     |
| `count`            | total reminders shown                | `0`     |

## Layout

```
azkar-reminder/
├── azkar_reminder.py     # the application (PySide6)
├── run.sh                # launcher
├── install.sh            # user install / uninstall (menu + autostart)
├── data/
│   ├── azkar.json        # the 23 azkar (text + meaning + audio mapping)
│   ├── icon.png          # tray icon (from the original Thaker.exe)
│   └── audio/            # 23 original recitations (WAV, from MYDATA.BNC)
├── RE_NOTES.md           # reverse-engineering findings
└── README.md
```

`../extract_iyz.py` is the standalone extractor for the original installer's
`.iyz`/`.idx` archive format (rolling-key XOR + zlib), in case you want to
re-extract the original files.

## Notes & fidelity

- The original used shaped, image-heavy Delphi forms; this port uses clean Qt
  styling while preserving the behaviour, content and audio.
- The azkar order and text follow the original's documented list of 23.
- Audio is the original recording (11025 Hz, 8-bit mono WAV), unchanged.