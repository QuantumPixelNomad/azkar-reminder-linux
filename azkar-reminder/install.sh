#!/usr/bin/env bash
#
# Install the Athkar Reminder (منبه الذاكرين) Linux port for the current user.
#
#   * Copies the app to ~/.local/share/azkar-reminder
#   * Adds an application-menu entry
#   * Adds an autostart entry (runs when you log in, like the original)
#
# No root required. Uninstall with:  ./install.sh --uninstall
#
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEST="$HOME/.local/share/azkar-reminder"
APPS_DIR="$HOME/.local/share/applications"
AUTOSTART_DIR="$HOME/.config/autostart"
DESKTOP_FILE="azkar-reminder.desktop"

uninstall() {
    rm -rf "$DEST"
    rm -f "$APPS_DIR/$DESKTOP_FILE" "$AUTOSTART_DIR/$DESKTOP_FILE"
    command -v update-desktop-database >/dev/null 2>&1 && \
        update-desktop-database "$APPS_DIR" >/dev/null 2>&1 || true
    echo "Uninstalled Athkar Reminder."
    exit 0
}
[ "${1:-}" = "--uninstall" ] && uninstall

# Basic dependency check.
if ! python3 -c "import PySide6" >/dev/null 2>&1; then
    echo "ERROR: PySide6 is required. Install it, e.g.:  sudo apt install python3-pyside6" >&2
    exit 1
fi

mkdir -p "$DEST" "$APPS_DIR" "$AUTOSTART_DIR"
cp -r "$SRC/azkar_reminder.py" "$SRC/data" "$SRC/run.sh" "$DEST/"
chmod +x "$DEST/run.sh" "$DEST/azkar_reminder.py"

make_desktop() {
    local target="$1" autostart="$2"
    cat > "$target" <<EOF
[Desktop Entry]
Type=Application
Name=Athkar Reminder
Name[ar]=منبه الذاكرين
GenericName=Athkar Reminder
Comment=Periodic Islamic remembrance (athkar) reminder with audio
Comment[ar]=تذكير دوري بالأذكار مع الصوت
Exec=$DEST/run.sh
Icon=$DEST/data/icon.png
Terminal=false
Categories=Utility;Spirituality;
StartupNotify=false
X-GNOME-Autostart-enabled=$autostart
EOF
}

make_desktop "$APPS_DIR/$DESKTOP_FILE" "true"
make_desktop "$AUTOSTART_DIR/$DESKTOP_FILE" "true"

command -v update-desktop-database >/dev/null 2>&1 && \
    update-desktop-database "$APPS_DIR" >/dev/null 2>&1 || true

echo "Installed to: $DEST"
echo "  - Application menu entry: Athkar Reminder (منبه الذاكرين)"
echo "  - Autostart on login:     $AUTOSTART_DIR/$DESKTOP_FILE"
echo
echo "Launch now with:  $DEST/run.sh"