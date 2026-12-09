# Reverse-engineering notes — منبه الذاكرين (Thaker)

Source media: `/home/mohammed/Desktop/منبه الذاكرين/`
(`Setup.exe`, `Setup.iyz`, `Setup.idx`, `Data.iyz`, `Data.idx`, `Desktop_.ini`).

Analyzed with REA (Hopper provider) + `objdump`/`pefile`. The Delphi binaries are
stripped of symbols and mix code/data, so Hopper's decompiler was unreliable;
the decisive facts below were confirmed from raw `objdump` disassembly and from
successfully round-tripping the extracted data.

## 1. What the software is

* **Name:** منبه الذاكرين ("Reminder of those who remember Allah"), internal name
  **Thaker** (ذاكر). Version 1, built 2001, in **Borland Delphi** (VCL).
* **Purpose:** a background/system-tray reminder that periodically shows an
  Islamic remembrance (dhikr) and plays its recorded recitation, so the user is
  not cut off from dhikr while using the computer. Confirmed by the shipped
  `معلومات مهمة.htm` ("important information") and `تقييم.txt` (feedback form).
* It installs a **Startup** shortcut (`sm4` in `setup.iss`), i.e. it auto-runs at
  logon, and minimizes to the tray.

## 2. The installer archive format (cracked)

The installer is a Delphi "SmartSetup"-style packer (uninstaller `uninstyler.exe`
/ `uniss32.ex_`, build string `2.18.0475.0012`). It is **not** Inno Setup /
InstallShield / NSIS.

* `*.idx` — plain-text index, CRLF lines:
  `destination*archive*offset*compressed_size*uncompressed_size`
  (`%appfolder%` is the install dir; filenames are Windows-1256 Arabic).
* `*.iyz` — concatenated per-file blobs at the given offsets. Offsets are
  cumulative and the last entry ends exactly at EOF (verified).

Each blob is **encrypted with a rolling-key XOR, then contains a 16-byte header
plus a zlib stream**. The decrypt routine is `Setup.exe` function `0x4498F8`,
called from the extractor `0x44DCFC` with initial key `0x3CAE`:

```
key = 0x3CAE
for each cipher byte c:
    plain = c XOR (key >> 8)          # high byte of the 16-bit key
    key   = ((key + c) * 0xE4FD + 0x9DD0) & 0xFFFF
```

Decrypted blob layout (little-endian):

| offset | size | meaning                                   |
|--------|------|-------------------------------------------|
| 0      | 4    | magic/signature                           |
| 4      | 4    | zlib payload size (= compressed_size − 16)|
| 8      | 4    | uncompressed size                         |
| 12     | 4    | checksum                                  |
| 16     | …    | zlib stream (`78 DA`)                     |

`extract_iyz.py` (in this repo) implements this and reproduces every file with
exact size matches.

### Extracted contents

From `Setup.idx`/`Setup.iyz`: `uniss32.ex_` (uninstaller), `setup.iss` (install
script), `//BILLBOARD`, `//BACKLOGO` (installer graphics).

From `Data.idx`/`Data.iyz` (the actual application):

| file           | size      | role                          |
|----------------|-----------|-------------------------------|
| `Thaker.exe`   | 1,343,488 | the Delphi application        |
| `Mydata.bnc`   | 2,128,642 | azkar audio database          |
| `Config.dat`   | 256       | settings                      |
| `تقييم.txt`     | 907       | feedback form                 |
| `معلومات مهمة.htm` | 48,575 | documentation / azkar list  |

## 3. The application (`Thaker.exe`)

Delphi VCL, PE32. Key components/strings recovered: `TCoolTrayIcon`,
`TCoolForm` (shaped/transparent forms), `TALScrollingText` (marquee), `TOdometer`
(counters), `TClock` (`OnMinute`), `TSpinButton`, `TImgBtn`.

### Forms (from the DFM resources, `TPF0`)

* **TForm1** — main window, borderless, `wsMinimized`, tray icon
  (`Hint = منبه الذاكرين`). Contains the scrolling text
  ("بسم الله الرحمن الرحيم وبه نستعين"), three odometers (2/6/8 digits), a clock,
  a spin button, and the tray popup menu:
  * `N1` تشغيل (Enable), `N2` تعطيل (Disable), `N3` لوحة البرنامج (Panel),
    `N4` عن البرنامج (About), `N6` إنهاء (Exit).
* **TForm2** — the reminder popup: borderless, `fsStayOnTop`, desktop-centered,
  shaped background image; a clickable shape to dismiss.
* **TForm3** — a two-button dialog; **TForm4** — a small panel;
  **TStartupForm** — a splash shown ~5 s (`TTimer.Interval = 5000`) at launch;
  **TFormMaskGenerator** — a design-time mask tool (not used at runtime).

### Behaviour (from handler disassembly)

* `Clock1Minute` (`0x44CA3C`) sets a minute flag; timing uses `SetTimer`/
  `KillTimer` (user32).
* The interval is a **2-digit value, 1..99 minutes**, adjusted with the spin
  button (`SpinButton1DownClick` `0x44C49C` increments, clamped at `0x63`=99) and
  persisted to `Config.dat` (`FormCreate` `0x44C2EC` reads/writes it).
* Audio: **`winmm!sndPlaySoundA`**. The app extracts `FILE0.WAV … FILE22.WAV`
  from `MYDATA.BNC` and plays the selected one.
* Enable/disable toggles the reminder; counters (odometers) track totals.

## 4. The data file (`Mydata.bnc`)

Custom file-bank with signature **`IMR BUR`**. It stores **23 WAV recitations**
(11025 Hz, 8-bit mono), one per azkar, back-to-back with small record headers.
There is **no text** in the file (the "Arabic-looking" bytes are audio noise).
The azkar **text** is the ordered list of 23 in `معلومات مهمة.htm`.

All 23 WAVs were extracted byte-for-byte (see `data/audio/azkar_00..22.wav`).
Durations range ~2 s to ~21 s.

**Audio↔text ordering:** the bank's record order is *rotated by one* relative to
the text list: `FILE0` recites dhikr #2 and dhikr #1's recitation is the last
record (`FILE22`). Detected by correlating recitation duration with text length
(identity r=0.50 vs shift−1 r=0.96). `data/azkar.json` therefore maps text id `n`
to `azkar_{(n-2) mod 23}.wav`.

## 5. Port mapping (Windows → Linux)

| Original                         | Port                                        |
|----------------------------------|---------------------------------------------|
| Delphi VCL `TCoolTrayIcon`       | PySide6 `QSystemTrayIcon` (KDE SNI)         |
| `SetTimer` / minute clock        | `QTimer` (interval in minutes)              |
| `sndPlaySoundA` on extracted WAV | `paplay`/`aplay` on the extracted WAV       |
| `Config.dat`                     | `~/.config/azkar-reminder/config.json`      |
| Startup shortcut                 | `~/.config/autostart/azkar-reminder.desktop`|
| Shaped image popup (Form2)       | Styled frameless stay-on-top Qt popup       |
| Odometer counters                | persisted `count` shown in the popup        |

The 23 azkar text + original audio are preserved in `data/`.