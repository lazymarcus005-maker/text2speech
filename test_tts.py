#!/usr/bin/env python3
"""Smoke-test TTS before wiring up hooks."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tts import speak

text = "Hello. Claude Code text to speech is working correctly."
print(f"Speaking: {text!r}")
ok = speak(text)
if ok:
    print("TTS succeeded.")
else:
    print("No TTS backend found. Install espeak-ng or pyttsx3 and try again.")
    sys.exit(1)
