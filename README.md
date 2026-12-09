# منبه الذاكرين — Athkar Reminder (Linux port)

Native **Kubuntu/Linux** port of the 2001 Windows Delphi application
**"منبه الذاكرين" (Thaker)** — a tray reminder that periodically shows an Islamic
remembrance (dhikr) and plays its recorded recitation.

The original installer and app were reverse-engineered (see
[`azkar-reminder/RE_NOTES.md`](azkar-reminder/RE_NOTES.md)); the **23 original
recitations were extracted byte-for-byte** from the installer's data archive and
are preserved in `azkar-reminder/data/audio/`.

## Quick start

```bash
cd azkar-reminder
./run.sh          # run now (tray app)
./install.sh      # menu entry + autostart (no root)
```

Requires Python 3 + PySide6 and `paplay`/`aplay`. See
[`azkar-reminder/README.md`](azkar-reminder/README.md) for full usage.

## Repository layout

```
extract_iyz.py            # standalone extractor for the original .iyz/.idx installer archive
azkar-reminder/
  azkar_reminder.py       # the application (PySide6 / KDE-friendly)
  run.sh / install.sh     # launcher / user install
  data/azkar.json         # the 23 azkar (text + meaning + audio mapping)
  data/audio/             # 23 original recitations (WAV)
  data/icon.png           # tray icon from the original Thaker.exe
  README.md / RE_NOTES.md # usage / reverse-engineering findings
```

## Re-extracting the original files

`extract_iyz.py` implements the installer's archive format (rolling-key XOR +
zlib). Point it at a folder containing the original `Setup.idx`/`Data.idx` and
`.iyz` files to reproduce `Thaker.exe`, `Mydata.bnc`, etc.:

```bash
python3 extract_iyz.py "/path/to/original/folder" ./extracted
```

The reverse-engineering evidence bundle and the extracted original Windows
binaries are kept locally (not committed); see `RE_NOTES.md` for the analysis.