#!/usr/bin/env python3
"""
TTS webhook server — listens locally, receives Claude Code hook payloads, speaks them.

Use this when Claude Code is running on a remote machine and you want TTS
on your local machine. Run the server locally, then point the hooks at it
via curl.

Usage:
  python3 server.py [--port 8765] [--host 127.0.0.1]

Endpoints:
  POST /speak   {"message": "text to speak"}
  POST /hook    raw Claude Code hook JSON payload

Claude Code hook config for remote-to-local TTS
(add to ~/.claude/settings.json on the remote machine):

  {
    "hooks": {
      "Notification": [{"matcher": "", "hooks": [{"type": "command",
        "command": "curl -s -X POST http://<your-local-ip>:8765/hook -H 'Content-Type: application/json' -d @-"}]}],
      "Stop": [{"matcher": "", "hooks": [{"type": "command",
        "command": "curl -s -X POST http://<your-local-ip>:8765/hook -H 'Content-Type: application/json' -d @-"}]}]
    }
  }
"""

from http.server import HTTPServer, BaseHTTPRequestHandler
import argparse
import json
import os
import sys
import threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tts import speak


def last_assistant_message(transcript_path: str) -> str:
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
                b.get("text", "")
                for b in content
                if isinstance(b, dict) and b.get("type") == "text"
            ]
            text = " ".join(t for t in texts if t)
            if text:
                return text

    return ""


def extract_message(data: dict) -> str:
    event = data.get("hook_event_name", "")

    if event == "Notification":
        return data.get("message", "")

    if event == "Stop":
        path = data.get("transcript_path", "")
        msg = last_assistant_message(path) if path else ""
        return msg or "Claude has finished."

    # /speak endpoint or unknown event — fall back to message field
    return data.get("message", "")


class TTSHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        print(f"[{args[1]}] {fmt % args[2:]}")

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length)

        try:
            data = json.loads(body)
        except json.JSONDecodeError:
            self._json(400, {"error": "invalid JSON"})
            return

        if self.path == "/speak":
            message = data.get("message", "")
        elif self.path == "/hook":
            message = extract_message(data)
        else:
            self._json(404, {"error": "unknown endpoint"})
            return

        if message:
            threading.Thread(target=speak, args=(message,), daemon=True).start()
            self._json(200, {"spoken": message[:120]})
        else:
            self._json(200, {"status": "no message"})

    def _json(self, status: int, body: dict) -> None:
        payload = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


def main() -> None:
    parser = argparse.ArgumentParser(description="TTS webhook server for Claude Code hooks")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()

    hook_cmd = f"curl -s -X POST http://{args.host}:{args.port}/hook -H 'Content-Type: application/json' -d @-"
    config = {
        "hooks": {
            "Notification": [{"matcher": "", "hooks": [{"type": "command", "command": hook_cmd}]}],
            "Stop": [{"matcher": "", "hooks": [{"type": "command", "command": hook_cmd}]}],
        }
    }

    print(f"TTS server listening on http://{args.host}:{args.port}")
    print()
    print("Add this to ~/.claude/settings.json on the machine running Claude Code:")
    print(json.dumps(config, indent=2))
    print()

    HTTPServer((args.host, args.port), TTSHandler).serve_forever()


if __name__ == "__main__":
    main()
