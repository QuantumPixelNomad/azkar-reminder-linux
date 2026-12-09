# دليل إعادة النقل / Re-porting Guide — منبه الذاكرين (Thaker)

**بالعربية:** هذا المستند يشرح كل ما تم استخراجه من البرنامج الأصلي (ويندوز، دلفي 2001)
وكيفية إعادة نقله إلى أي نظام آخر. يتضمّن صيغة أرشيف المثبّت وطريقة فكّه، وبنية ملف
الأذكار الصوتية، وبنية التطبيقOriginal ومعالجات الأحداث، وخريطة مطابقة الصوت للنص،
وأخطاء يجب تجنّبها. كل الملفات الأصلية موجودة في `original/` والأدلة في `re/`.

**In English:** everything recovered from the original 2001 Delphi Windows app and
how to port it again to any platform: the installer archive format + decryption,
the audio-database layout, the application structure and event handlers, the
audio↔text mapping, and pitfalls to avoid. Original files are in `original/`,
REA evidence in `re/`, parsed UI forms in `docs/dfm/`.

---

## 1. Source media / الوسائط الأصلية

`original/installer/` — the shipped distribution:

| file | role |
|------|------|
| `Setup.exe` | Delphi "SmartSetup" installer (PE32). Build `2.18.0475.0012`, uninstaller `uninstyler.exe`/`uniss32.ex_`. |
| `Setup.idx` / `Setup.iyz` | index + archive for installer internals (uninstaller, `setup.iss`, billboard/logo). |
| `Data.idx` / `Data.iyz` | index + archive for the **application** payload. |
| `Desktop_.ini` | stray date stamp. |

`original/extracted/` — the decoded payload (reproduce with `extract_iyz.py`):

| file | size | role |
|------|------|------|
| `Thaker.exe` | 1,343,488 | the Delphi VCL application |
| `Mydata.bnc` | 2,128,642 | bank of 23 WAV recitations ("IMR BUR") |
| `Config.dat` | 256 | saved settings |
| `setup.iss` | 2,760 | install script (files, shortcuts, startup) |
| `تقييم.txt` | 907 | feedback form |
| `معلومات مهمة.htm` | 48,575 | documentation + the ordered list of 23 azkar |

## 2. Installer archive format / صيغة الأرشيف

**Not** Inno Setup / InstallShield / NSIS.

`*.idx` — CRLF text lines:
```
destination*archive*offset*compressed_size*uncompressed_size
```
`%appfolder%` = install dir; filenames are **Windows-1256** (Arabic). Offsets are
cumulative byte offsets into the `.iyz`; the last entry ends exactly at EOF.

`*.iyz` — concatenated per-file blobs. Each blob = **rolling-key XOR** over
(16-byte header + zlib stream).

Decrypt (from `Setup.exe` `0x4498F8`, called by extractor `0x44DCFC`, key `0x3CAE`):
```
key = 0x3CAE
for c in blob:
    plain = c ^ (key >> 8)
    key   = ((key + c) * 0xE4FD + 0x9DD0) & 0xFFFF
```
Decrypted layout (little-endian):
```
[0:4]   magic
[4:4]   zlib payload size  (= compressed_size - 16)
[8:4]   uncompressed size
[12:4]  checksum
[16:]   zlib stream (78 DA)
```
`extract_iyz.py` (repo root) implements this and verifies sizes. Usage:
```
python3 extract_iyz.py original/installer ./out
```

## 3. Audio database `Mydata.bnc` / قاعدة الأذكار الصوتية

Signature **`IMR BUR`**. Header carries two Windows-1256 date strings
(`07-19-200119:45`) and a record count (`0x17` = 23). Then 23 records, each a small
binary header (~24 bytes: marker `0x0A`, a 10-byte id/timestamp, zeros, a 4-byte
WAV size, zeros) followed by a raw **RIFF/WAVE** blob (11025 Hz, 8-bit unsigned
mono). There is **no text** in the file.

Extract by scanning `RIFF`+`WAVE` and reading the size field:
```
off = index of b'RIFF'; size = u32(buf[off+4:off+8]); wav = buf[off:off+8+size]
```

**Audio↔text ordering (important):** the bank order is *rotated by one* relative
to the documented text list. `FILE0` recites dhikr **#2**; dhikr **#1**'s
recitation is the **last** record. Verified by correlating recitation duration
with text length (identity r≈0.50, shift−1 r≈0.96). Mapping used by the port:
```
text id n  ->  audio record (n-2) mod 23
```
The azkar **text** (ordered 1..23) is in `معلومات مهمة.htm` and also as a
Windows-1256 ShortString array inside `Thaker.exe` at ~`0x4C0D4`.

## 4. Application structure / بنية التطبيق

Delphi VCL, stripped symbols, code/data interleaved (Hopper decompiler unreliable;
use `objdump` at known entry points). Components: `TCoolTrayIcon`, `TCoolForm`
(shaped/transparent), `TALScrollingText` (marquee), `TOdometer` (counters),
`TClock` (`OnMinute`), `TSpinButton`, `TImgBtn`.

Forms (parsed DFM in `docs/dfm/`):
* `TForm1` main, borderless, minimized-to-tray; tray menu N1 تشغيل / N2 تعطيل /
  N3 لوحة البرنامج / N4 عن البرنامج / N6 إنهاء; scrolling text; odometers 2/6/8 digits.
* `TForm2` reminder popup: borderless, stay-on-top, centered, shaped image.
* `TForm3` two-button dialog; `TForm4` small panel; `TStartupForm` splash
  (`TTimer.Interval=5000`); `TFormMaskGenerator` design-time only.

Key handlers (RVA):
| handler | addr | behaviour |
|---------|------|-----------|
| `FormCreate` | 0x44C2EC | load/save `Config.dat`; reads two odometer values |
| `Clock1Minute` | 0x44CA3C | sets minute flag `0x464980` |
| `N1Click` (enable) | 0x44CA54 | clears flag |
| `N2Click` (disable) | 0x44CA6C | stops reminder |
| `SpinButton1DownClick` | 0x44C49C | interval++ clamped at 0x63 (99) |
| `SpinButton1UpClick` | 0x44C73C | writes interval to `Config.dat` |
| archive loader | 0x44C830 | builds `FILE%d`+`.WAV`, reads `MYDATA.BNC` |
| decrypt | 0x4498F8 | rolling-XOR (installer) |

Timing: `SetTimer`/`KillTimer` (user32); interval = 2-digit odometer, **1..99 min**.
Audio: **`winmm!sndPlaySoundA`** on the extracted `FILE%d.WAV`.
Method table (name→addr) lives in `.data` ~`0x4B5B0`; entries are
`[len][name][2 bytes][addr32]`.

## 5. Re-porting checklist / خطوات إعادة النقل

1. Extract payload: `python3 extract_iyz.py original/installer ./out`.
2. Pull the 23 WAVs from `Mydata.bnc` (§3); keep them byte-exact.
3. Take the ordered azkar text from `معلومات مهمة.htm` (or the exe string array).
4. Apply the rotation mapping `n -> (n-2) mod 23` (§3).
5. Build a tray app: periodic timer (1..99 min) → show dhikr + play its WAV;
   tray menu enable/disable/settings/about/exit; persist interval+counters;
   autostart entry.
6. On **Wayland/KDE** prefer a desktop notification as the primary reminder
   (a custom stay-on-top window is not guaranteed to be visible); keep any extra
   window optional.
7. Verify audio actually plays (check the sound server sink-inputs), and never
   let a stale in-memory config overwrite the on-disk config on exit.

## 6. Pitfalls encountered / أخطاء وقعنا فيها

* **Audio rotation** (§3): assuming bank order == text order pairs every dhikr
  with its neighbour's recitation.
* **Wayland visibility**: `WindowStaysOnTopHint` is ignored; spontaneous windows
  can land behind the active window / on another virtual desktop.
* **Config clobber**: saving config in a quit/SIGTERM handler lets a terminated
  old instance overwrite newer settings (e.g. re-disabling sound).
* **8-bit WAV lead-in** looks like silence in a hexdump; measure RMS over the
  whole file before concluding the audio is silent.

## 7. Evidence / الأدلة

`re/evidence_bundle.json` — full REA evidence ledger (Hopper provider) for the
installer and app analysis. `docs/dfm/*.txt` — parsed Delphi form resources.