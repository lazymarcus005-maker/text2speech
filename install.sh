#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "=== Claude Code TTS Hook — Setup ==="
echo

# System TTS engine (espeak-ng as offline fallback on Linux)
if command -v apt-get &>/dev/null; then
    echo "Installing espeak-ng..."
    sudo apt-get install -y espeak-ng libespeak-ng1
elif command -v brew &>/dev/null; then
    echo "macOS: built-in 'say' command will be used — no extra install needed."
elif command -v dnf &>/dev/null; then
    echo "Installing espeak-ng..."
    sudo dnf install -y espeak-ng
fi

echo "Installing Python package pyttsx3..."
pip3 install --quiet pyttsx3

echo
echo "Testing TTS..."
python3 "$SCRIPT_DIR/test_tts.py"

echo
echo "=== Ready ==="
echo
echo "Option A — Direct hook (TTS runs where Claude Code runs):"
echo "  Add to ~/.claude/settings.json:"
cat <<JSON
{
  "hooks": {
    "Notification": [{"matcher": "", "hooks": [{"type": "command", "command": "python3 $SCRIPT_DIR/hook.py"}]}],
    "Stop":         [{"matcher": "", "hooks": [{"type": "command", "command": "python3 $SCRIPT_DIR/hook.py"}]}]
  }
}
JSON
echo
echo "Option B — Webhook server (TTS on your local machine, Claude Code on remote):"
echo "  1. Run on your local machine:  python3 $SCRIPT_DIR/server.py"
echo "  2. The server prints the settings.json snippet to add on the remote."
