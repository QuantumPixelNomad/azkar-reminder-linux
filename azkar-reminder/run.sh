#!/usr/bin/env bash
# Launch the Athkar Reminder port.
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "$DIR/azkar_reminder.py" "$@"