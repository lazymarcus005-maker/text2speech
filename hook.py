#!/usr/bin/env python3
"""
Claude Code hook script — reads hook event messages aloud via TTS.

Receives JSON on stdin from Claude Code, extracts the message text,
and speaks it using the best available TTS backend.

Supported events:
  Notification  — speaks the notification message directly
  Stop          — reads the last assistant reply from the transcript file

Configure in ~/.claude/settings.json (global) or .claude/settings.json (project):

  {
    "hooks": {
      "Notification": [{"matcher": "", "hooks": [{"type": "command", "command": "python3 /full/path/to/hook.py"}]}],
      "Stop":         [{"matcher": "", "hooks": [{"type": "command", "command": "python3 /full/path/to/hook.py"}]}]
    }
  }
"""

import json
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tts import speak


def last_assistant_message(transcript_path: str) -> str:
    """Return the text of the last assistant message in the JSONL transcript."""
    try:
        with open(transcript_path, "r") as f:
            lines = f.readlines()
    except OSError:
        return ""

    for line in reversed(lines):
        line = line.strip()
        if not line:
            continue
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            continue

        if entry.get("role") != "assistant":
            continue

        content = entry.get("content", "")
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            texts = [
                block.get("text", "")
                for block in content
                if isinstance(block, dict) and block.get("type") == "text"
            ]
            text = " ".join(t for t in texts if t)
            if text:
                return text

    return ""


def main() -> None:
    try:
        data = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        sys.exit(0)

    event = data.get("hook_event_name", "")
    message = ""

    if event == "Notification":
        message = data.get("message", "")

    elif event == "Stop":
        transcript_path = data.get("transcript_path", "")
        if transcript_path:
            message = last_assistant_message(transcript_path)
        if not message:
            message = "Claude has finished."

    if message:
        speak(message)

    sys.exit(0)


if __name__ == "__main__":
    main()
