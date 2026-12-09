#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: 0BSD
"""
منبه الذاكرين — Athkar Reminder (Thaker)
Native Kubuntu/Linux port of the 2001 Delphi Windows application.

Reverse-engineered from the original installer (Setup.exe) and application
(Thaker.exe). See RE_NOTES.md for the analysis. This port reproduces the
original behaviour:

  * Runs in the system tray (the original used TCoolTrayIcon).
  * Every N minutes it shows a stay-on-top reminder with one of the 23 azkar
    and plays its recorded recitation (the original used sndPlaySoundA on
    WAV files extracted from MYDATA.BNC).
  * Tray menu: enable / disable / control panel / about / exit
    (تشغيل / تعطيل / لوحة البرنامج / عن البرنامج / إنهاء).
  * An adjustable interval (the original used a 2-digit odometer, 1..99).
  * Counters of how many times the reminder has been shown.
  * Settings persist between runs (the original used Config.dat).
  * Starts with the desktop session (the original added a Startup shortcut).

Audio is the original recitation, extracted byte-for-byte from MYDATA.BNC.
"""

import json
import os
import shutil
import signal
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QSize, QLockFile
from PySide6.QtGui import QAction, QFont, QIcon, QPixmap, QColor, QGuiApplication
from PySide6.QtWidgets import (
    QApplication, QSystemTrayIcon, QMenu, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QSpinBox, QCheckBox, QDialog, QFrame, QSizePolicy,
)

APP_ID = "azkar-reminder"
APP_NAME_AR = "منبه الذاكرين"
APP_NAME_EN = "Athkar Reminder"

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
CONFIG_DIR = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / APP_ID
CONFIG_FILE = CONFIG_DIR / "config.json"

DEFAULT_CONFIG = {
    "enabled": True,
    "interval_minutes": 10,     # original odometer range was 1..99
    "sound": True,
    "show_meaning": True,
    "index": 0,                 # next azkar to show (cycles in order)
    "count": 0,                 # total reminders shown (the odometer counters)
    "display_seconds": 0,       # 0 = auto (audio length + grace)
    "popup": False,             # show the extra center window (notification is primary)
}

AUDIO_LOG = CONFIG_DIR / "audio.log"


# --------------------------------------------------------------------------- #
# Configuration
# --------------------------------------------------------------------------- #
def load_config():
    cfg = dict(DEFAULT_CONFIG)
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            cfg.update(json.load(f))
    except (OSError, ValueError):
        pass
    return cfg


def save_config(cfg):
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    tmp = CONFIG_FILE.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
    tmp.replace(CONFIG_FILE)


def load_azkar():
    with open(DATA_DIR / "azkar.json", "r", encoding="utf-8") as f:
        return json.load(f)["azkar"]


# --------------------------------------------------------------------------- #
# Audio playback (original used winmm sndPlaySoundA; we use the desktop server)
# --------------------------------------------------------------------------- #
class AudioPlayer:
    """Play a WAV via the desktop sound server. Tries several players and logs
    failures so a silent reminder can be diagnosed."""

    def __init__(self):
        self.players = [c for c in ("paplay", "pw-play", "aplay", "ffplay")
                        if shutil.which(c)]
        self.player = self.players[0] if self.players else None
        self._proc = None
        self.last_error = None

    def _cmd(self, player, path):
        if player == "paplay":
            return ["paplay", str(path)]
        if player == "pw-play":
            return ["pw-play", str(path)]
        if player == "aplay":
            return ["aplay", "-q", str(path)]
        return ["ffplay", "-nodisp", "-autoexit", "-loglevel", "error", str(path)]

    def _log(self, msg):
        try:
            CONFIG_DIR.mkdir(parents=True, exist_ok=True)
            with open(AUDIO_LOG, "a", encoding="utf-8") as f:
                f.write(msg + "\n")
        except OSError:
            pass

    def play(self, path):
        if not Path(path).exists():
            self.last_error = f"missing file {path}"
            self._log(self.last_error)
            return
        self.stop()
        for player in self.players:
            try:
                err = open(AUDIO_LOG, "ab") if CONFIG_DIR.exists() else subprocess.DEVNULL
                self._proc = subprocess.Popen(
                    self._cmd(player, path),
                    stdout=subprocess.DEVNULL, stderr=err,
                )
                self.player = player
                self.last_error = None
                return
            except OSError as e:
                self._log(f"{player} failed: {e}")
                self._proc = None
        self.last_error = "no working audio player"
        self._log(self.last_error)

    def stop(self):
        if self._proc and self._proc.poll() is None:
            try:
                self._proc.terminate()
            except OSError:
                pass
        self._proc = None


def wav_duration_seconds(path):
    """Parse the WAV header to estimate playback length."""
    try:
        import wave
        with wave.open(str(path), "rb") as w:
            return w.getnframes() / float(w.getframerate())
    except Exception:
        return 8.0


# --------------------------------------------------------------------------- #
# Reminder popup (the original Form2: borderless, stay-on-top, centered)
# --------------------------------------------------------------------------- #
class ReminderPopup(QWidget):
    def __init__(self, azkar, count, show_meaning, audio_seconds, parent=None):
        super().__init__(parent)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, False)
        self.setObjectName("reminderPopup")
        self.setMinimumWidth(560)
        self.setMaximumWidth(720)

        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 20)
        root.setSpacing(14)

        header = QLabel(APP_NAME_AR)
        header.setObjectName("popupHeader")
        header.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.addWidget(header)

        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setObjectName("popupDivider")
        root.addWidget(line)

        self.text = QLabel(azkar["text"])
        self.text.setObjectName("popupText")
        self.text.setWordWrap(True)
        self.text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.text.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.text.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        root.addWidget(self.text, 1)

        if show_meaning and azkar.get("meaning"):
            meaning = QLabel(azkar["meaning"])
            meaning.setObjectName("popupMeaning")
            meaning.setWordWrap(True)
            meaning.setAlignment(Qt.AlignmentFlag.AlignCenter)
            root.addWidget(meaning)

        footer = QHBoxLayout()
        self.counter = QLabel(f"الذكر رقم {azkar['id']}  •  {count} مرة")
        self.counter.setObjectName("popupCounter")
        footer.addWidget(self.counter)
        footer.addStretch(1)
        close_btn = QPushButton("إغلاق")
        close_btn.setObjectName("popupClose")
        close_btn.clicked.connect(self.close)
        footer.addWidget(close_btn)
        root.addLayout(footer)

        self.setStyleSheet(POPUP_QSS)

        # Auto-close after the recitation plus a short grace period.
        dwell = max(audio_seconds + 3.0, 8.0)
        QTimer.singleShot(int(dwell * 1000), self.close)

    def show_centered(self):
        self.adjustSize()
        screen = QGuiApplication.primaryScreen().availableGeometry()
        x = screen.x() + (screen.width() - self.width()) // 2
        y = screen.y() + (screen.height() - self.height()) // 3
        self.move(x, y)
        self.show()
        self.raise_()


POPUP_QSS = """
#reminderPopup {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                stop:0 #0e3b2e, stop:1 #0a2a21);
    border: 2px solid #c9a44c;
    border-radius: 14px;
}
#popupHeader { color: #c9a44c; font-size: 15px; font-weight: bold; }
#popupDivider { color: #c9a44c; background: #c9a44c; max-height: 1px; }
#popupText { color: #ffffff; font-size: 26px; line-height: 1.6; padding: 8px; }
#popupMeaning { color: #b8c9c0; font-size: 12px; font-style: italic; }
#popupCounter { color: #c9a44c; font-size: 12px; }
#popupClose {
    background: #c9a44c; color: #0a2a21; border: none;
    border-radius: 6px; padding: 6px 18px; font-weight: bold;
}
#popupClose:hover { background: #e0bd63; }
"""


# --------------------------------------------------------------------------- #
# Control panel (the original "لوحة البرنامج")
# --------------------------------------------------------------------------- #
class ControlPanel(QDialog):
    def __init__(self, app):
        super().__init__()
        self.app = app
        self.setWindowTitle(f"{APP_NAME_AR} — لوحة البرنامج")
        self.setWindowIcon(app.icon)
        self.setMinimumWidth(380)

        layout = QVBoxLayout(self)

        row = QHBoxLayout()
        row.addWidget(QLabel("الفترة بين التذكيرات (دقائق):"))
        self.interval = QSpinBox()
        self.interval.setRange(1, 99)
        self.interval.setValue(app.cfg["interval_minutes"])
        row.addWidget(self.interval)
        layout.addLayout(row)

        self.sound = QCheckBox("تشغيل الصوت")
        self.sound.setChecked(app.cfg["sound"])
        layout.addWidget(self.sound)

        self.meaning = QCheckBox("إظهار المعنى بالإنجليزية")
        self.meaning.setChecked(app.cfg["show_meaning"])
        layout.addWidget(self.meaning)

        self.popup = QCheckBox("إظهار نافذة إضافية في وسط الشاشة")
        self.popup.setChecked(app.cfg.get("popup", False))
        layout.addWidget(self.popup)

        self.enabled = QCheckBox("تفعيل التذكير")
        self.enabled.setChecked(app.cfg["enabled"])
        layout.addWidget(self.enabled)

        self.count_label = QLabel()
        layout.addWidget(self.count_label)
        self._update_count()

        buttons = QHBoxLayout()
        test = QPushButton("تذكير الآن")
        test.clicked.connect(self._test)
        buttons.addWidget(test)
        sound_test = QPushButton("اختبار الصوت")
        sound_test.clicked.connect(self._test_sound)
        buttons.addWidget(sound_test)
        buttons.addStretch(1)
        save = QPushButton("حفظ")
        save.clicked.connect(self._save)
        buttons.addWidget(save)
        close = QPushButton("إغلاق")
        close.clicked.connect(self.close)
        buttons.addWidget(close)
        layout.addLayout(buttons)

    def _update_count(self):
        self.count_label.setText(f"عدد مرات التذكير: {self.app.cfg['count']}")

    def _test(self):
        self.app.show_reminder(force=True)

    def _test_sound(self):
        from PySide6.QtWidgets import QMessageBox
        path = DATA_DIR / "audio" / self.app.azkar[0]["audio"]
        self.app.audio.play(path)
        err = self.app.audio.last_error
        if err:
            QMessageBox.warning(self, "الصوت", f"تعذر تشغيل الصوت:\n{err}\nانظر: {AUDIO_LOG}")
        else:
            QMessageBox.information(
                self, "الصوت",
                f"تم تشغيل الصوت عبر: {self.app.audio.player}\n"
                "إذا لم تسمع شيئاً، تحقق من مستوى الصوت في النظام."
            )

    def _save(self):
        self.app.cfg["interval_minutes"] = self.interval.value()
        self.app.cfg["sound"] = self.sound.isChecked()
        self.app.cfg["show_meaning"] = self.meaning.isChecked()
        self.app.cfg["popup"] = self.popup.isChecked()
        self.app.cfg["enabled"] = self.enabled.isChecked()
        self.app.apply_config()
        self._update_count()


# --------------------------------------------------------------------------- #
# About dialog (the original "عن البرنامج")
# --------------------------------------------------------------------------- #
class AboutDialog(QDialog):
    def __init__(self, app):
        super().__init__()
        self.setWindowTitle(f"عن البرنامج — {APP_NAME_AR}")
        self.setWindowIcon(app.icon)
        layout = QVBoxLayout(self)
        title = QLabel(APP_NAME_AR)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size:22px; font-weight:bold; color:#0e3b2e;")
        layout.addWidget(title)
        body = QLabel(
            "منبه الذاكرين — نسخة لينكس\n"
            "Athkar Reminder (Thaker) — Linux port\n\n"
            "تذكير دوري بالأذكار مع الصوت.\n"
            "A periodic athkar reminder with the original recitations.\n\n"
            "Ported from the original 2001 Delphi application.\n"
            "Original audio preserved from MYDATA.BNC."
        )
        body.setWordWrap(True)
        body.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(body)
        ok = QPushButton("حسناً")
        ok.clicked.connect(self.close)
        layout.addWidget(ok, alignment=Qt.AlignmentFlag.AlignCenter)


# --------------------------------------------------------------------------- #
# Main application / tray controller
# --------------------------------------------------------------------------- #
class AzkarApp:
    def __init__(self, qapp):
        self.qapp = qapp
        self.cfg = load_config()
        self.azkar = load_azkar()
        self.audio = AudioPlayer()
        self.popup = None
        self.panel = None

        icon_path = DATA_DIR / "icon.png"
        self.icon = QIcon(str(icon_path)) if icon_path.exists() else QIcon()

        self.tray = QSystemTrayIcon(self.icon)
        self.tray.setToolTip(APP_NAME_AR)
        self._build_menu()
        self.tray.activated.connect(self._on_tray_activated)
        self.tray.show()

        self.timer = QTimer()
        self.timer.timeout.connect(self._on_tick)
        self.apply_config()

        # Let Ctrl+C / SIGTERM quit cleanly.
        signal.signal(signal.SIGINT, lambda *a: self.quit())
        signal.signal(signal.SIGTERM, lambda *a: self.quit())
        self._sig_timer = QTimer()
        self._sig_timer.timeout.connect(lambda: None)
        self._sig_timer.start(500)

    # -- menu -------------------------------------------------------------- #
    def _build_menu(self):
        menu = QMenu()
        self.act_enable = QAction("تشغيل (Enable)", menu)
        self.act_enable.setCheckable(True)
        self.act_enable.setChecked(self.cfg["enabled"])
        self.act_enable.triggered.connect(self._toggle_enabled)
        menu.addAction(self.act_enable)

        act_panel = QAction("لوحة البرنامج (Settings)…", menu)
        act_panel.triggered.connect(self.show_panel)
        menu.addAction(act_panel)

        act_now = QAction("تذكير الآن (Remind now)", menu)
        act_now.triggered.connect(lambda: self.show_reminder(force=True))
        menu.addAction(act_now)

        act_about = QAction("عن البرنامج (About)…", menu)
        act_about.triggered.connect(self.show_about)
        menu.addAction(act_about)

        menu.addSeparator()
        act_quit = QAction("إنهاء (Exit)", menu)
        act_quit.triggered.connect(self.quit)
        menu.addAction(act_quit)
        self.menu = menu
        self.tray.setContextMenu(menu)

    def _on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.show_panel()
        elif reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.show_reminder(force=True)

    # -- behaviour --------------------------------------------------------- #
    def apply_config(self):
        self.cfg["interval_minutes"] = max(1, min(99, int(self.cfg["interval_minutes"])))
        self.timer.setInterval(self.cfg["interval_minutes"] * 60 * 1000)
        if self.cfg["enabled"]:
            self.timer.start()
        else:
            self.timer.stop()
        self.act_enable.setChecked(self.cfg["enabled"])
        self.tray.setToolTip(
            f"{APP_NAME_AR} — كل {self.cfg['interval_minutes']} دقيقة"
            + ("" if self.cfg["enabled"] else " (معطل)")
        )
        save_config(self.cfg)

    def _toggle_enabled(self):
        self.cfg["enabled"] = self.act_enable.isChecked()
        self.apply_config()

    def _on_tick(self):
        if self.cfg["enabled"]:
            self.show_reminder()

    def show_reminder(self, force=False):
        if not self.azkar:
            return
        if self.popup is not None:
            try:
                self.popup.close()
            except RuntimeError:
                pass
            self.popup = None

        idx = self.cfg["index"] % len(self.azkar)
        azkar = self.azkar[idx]
        self.cfg["index"] = (idx + 1) % len(self.azkar)
        self.cfg["count"] += 1
        save_config(self.cfg)

        audio_path = DATA_DIR / "audio" / azkar["audio"]
        dur = wav_duration_seconds(audio_path)
        if self.cfg["sound"]:
            self.audio.play(audio_path)

        # Optional extra center window (off by default; the notification is the
        # primary, always-visible reminder on KDE/Wayland).
        if self.cfg.get("popup"):
            self.popup = ReminderPopup(
                azkar, self.cfg["count"], self.cfg["show_meaning"], dur
            )
            self.popup.show_centered()
            self.popup.raise_()
            self.popup.activateWindow()
            if self.popup.windowHandle():
                self.popup.windowHandle().requestActivate()

        # Guaranteed-visible channel on KDE/Wayland: the desktop notification
        # daemon always shows this on top, even if the custom popup is hidden.
        self.tray.showMessage(
            APP_NAME_AR,
            azkar["text"],
            QSystemTrayIcon.MessageIcon.Information,
            max(int(dur * 1000), 6000),
        )

    def show_panel(self):
        if self.panel is None:
            self.panel = ControlPanel(self)
        self.panel.interval.setValue(self.cfg["interval_minutes"])
        self.panel.sound.setChecked(self.cfg["sound"])
        self.panel.meaning.setChecked(self.cfg["show_meaning"])
        self.panel.enabled.setChecked(self.cfg["enabled"])
        self.panel._update_count()
        self.panel.show()
        self.panel.raise_()
        self.panel.activateWindow()

    def show_about(self):
        AboutDialog(self).exec()

    def quit(self):
        # Do NOT save here: config is already persisted on every change/tick.
        # Saving on exit would clobber newer on-disk settings with stale memory
        # (e.g. when an old instance is terminated).
        self.audio.stop()
        self.tray.hide()
        self.qapp.quit()


def main():
    qapp = QApplication(sys.argv)

    # Single instance: a second launch just exits (the tray app is already up).
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    lock = QLockFile(str(CONFIG_DIR / "instance.lock"))
    lock.setStaleLockTime(0)
    if not lock.tryLock(100):
        sys.stderr.write("Athkar Reminder is already running in the tray.\n")
        return 0

    qapp.setApplicationName(APP_ID)
    qapp.setApplicationDisplayName(APP_NAME_AR)
    qapp.setQuitOnLastWindowClosed(False)  # live in the tray

    if not QSystemTrayIcon.isSystemTrayAvailable():
        sys.stderr.write("System tray is not available on this desktop.\n")

    # Arabic-friendly default font.
    font = QFont()
    for fam in ("Noto Naskh Arabic", "Amiri", "Traditional Arabic", "Arial"):
        font.setFamily(fam)
        if QFont(font).exactMatch():
            break
    font.setPointSize(12)
    qapp.setFont(font)

    app = AzkarApp(qapp)
    # Greet once on launch (like the original startup splash) — optional.
    if "--no-greet" not in sys.argv:
        QTimer.singleShot(800, lambda: app.tray.showMessage(
            APP_NAME_AR,
            f"يعمل في الخلفية — تذكير كل {app.cfg['interval_minutes']} دقيقة",
            QSystemTrayIcon.MessageIcon.Information, 4000,
        ))
    sys.exit(qapp.exec())


if __name__ == "__main__":
    main()