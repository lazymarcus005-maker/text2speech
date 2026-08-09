#!/usr/bin/env python3
"""
FastAPI TTS server — speaks text via the best available backend (pyttsx3 / espeak-ng).

Replaces the old http.server-based server.py with a clean, Docker-Compose-ready API.

Endpoints:
  GET  /api/health      -> {"status":"ok","backend":"<backend>"}
  POST /api/speak       -> {"message":"text", "rate":160}
  POST /api/hook        -> raw Claude Code hook JSON payload
  GET  /                -> {"endpoints":[...]}
"""

import os
import json
import sys
import threading

# Make local imports work regardless of CWD
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from typing import Optional

from fastapi import FastAPI, Request
from pydantic import BaseModel

from tts import speak


# ---------------------------------------------------------------------------
# Helpers (kept in sync with server.py / hook.py logic)
# ---------------------------------------------------------------------------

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
        except Exception:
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

    # /api/speak or unknown event — fall back to message field
    return data.get("message", "")


def detect_backend() -> str:
    """Detect which backend speak() would use, without actually speaking."""
    try:
        import pyttsx3  # noqa: F401
        return "pyttsx3"
    except Exception:
        pass
    if sys.platform == "darwin":
        return "macos-say"
    return "espeak"


# ---------------------------------------------------------------------------
# App + models
# ---------------------------------------------------------------------------

app = FastAPI(title="Claude Code TTS Server", version="1.1.0")


class SpeakRequest(BaseModel):
    message: str = ""
    rate: Optional[int] = 160


def _speak_in_background(text: str, rate: Optional[int]) -> None:
    def run():
        # Keep backward-compatible: tts.speak uses its own default rate internally.
        # We honor the requested rate via a small rate-aware shim.
        _speak_with_rate(text, rate)

    threading.Thread(target=run, daemon=True).start()


def _speak_with_rate(text: str, rate: Optional[int]) -> None:
    """Speak text; if a custom rate is given, try to apply it via pyttsx3."""
    text = (text or "").strip()
    if not text:
        return
    if rate is not None:
        try:
            import pyttsx3

            engine = pyttsx3.init()
            engine.setProperty("rate", int(rate))
            engine.say(text)
            engine.runAndWait()
            return
        except Exception:
            pass
    # fall back to default speak()
    speak(text)


@app.get("/api/health")
def health():
    return {"status": "ok", "backend": detect_backend()}


@app.get("/")
def root():
    return {
        "service": "Claude Code TTS Server",
        "version": "1.1.0",
        "endpoints": [
            "GET  /api/health",
            "POST /api/speak",
            "POST /api/hook",
        ],
        "usage": 'curl -X POST localhost:8765/api/speak -H "Content-Type: application/json" -d \'{"message":"hello"}\'',
    }


@app.post("/api/speak")
def speak_endpoint(req: SpeakRequest):
    message = (req.message or "").strip()
    if not message:
        return {"status": "no message"}
    _speak_in_background(message, req.rate)
    return {"spoken": message[:120], "backend": detect_backend()}


@app.post("/api/hook")
async def hook_endpoint(request: Request):
    try:
        data = await request.json()
    except Exception:
        return {"error": "invalid JSON"}
    message = extract_message(data)
    if message:
        _speak_in_background(message, None)
        return {"spoken": message[:120], "backend": detect_backend()}
    return {"status": "no message"}


# ---------------------------------------------------------------------------
# CLI entrypoint (uvicorn)
# ---------------------------------------------------------------------------

def main() -> None:
    import uvicorn

    port = int(os.environ.get("TTS_PORT", "8765"))
    host = os.environ.get("TTS_HOST", "0.0.0.0")
    print(f"TTS server listening on http://{host}:{port}")
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    main()
