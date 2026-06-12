#!/usr/bin/env python3
"""Shared TTS engine — tries pyttsx3, then platform builtins, then espeak."""

import subprocess
import sys


def speak(text: str) -> bool:
    """Speak text aloud using the best available TTS backend. Returns True on success."""
    text = text.strip()
    if not text:
        return False

    # pyttsx3: offline, cross-platform (uses espeak/nsss/sapi5 under the hood)
    try:
        import pyttsx3
        engine = pyttsx3.init()
        engine.setProperty("rate", 160)
        engine.say(text)
        engine.runAndWait()
        return True
    except Exception:
        pass

    # macOS built-in
    if sys.platform == "darwin":
        try:
            subprocess.run(["say", text], check=True, timeout=60)
            return True
        except Exception:
            pass

    # Linux espeak-ng / espeak
    for cmd in ["espeak-ng", "espeak"]:
        try:
            subprocess.run([cmd, "-s", "150", text], check=True, timeout=60)
            return True
        except (FileNotFoundError, subprocess.CalledProcessError):
            continue

    return False
