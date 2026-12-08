"""Capture one spoken command with the Windows speech recognizer."""

import os
import subprocess


def listen():
    if os.name != "nt":
        print("Voice input requires Windows. You can still type a file command.")
        return ""

    script = """
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
Add-Type -AssemblyName System.Speech
$recognizer = [System.Speech.Recognition.SpeechRecognitionEngine]::new()
try {
    $recognizer.LoadGrammar([System.Speech.Recognition.DictationGrammar]::new())
    $recognizer.SetInputToDefaultAudioDevice()
    $result = $recognizer.Recognize([TimeSpan]::FromSeconds(6))
    if ($null -ne $result) {
        [Console]::WriteLine($result.Text)
    }
}
finally {
    $recognizer.Dispose()
}
"""
    print("Get ready to speak. Windows will start listening in a moment.", flush=True)
    try:
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=20,
            check=True,
        )
    except (OSError, subprocess.SubprocessError):
        print("Voice input failed. Check your microphone and installed Windows speech recognizer.")
        return ""

    spoken = result.stdout.strip()
    if not spoken:
        print("No speech recognized. Try again or type the command.")
        return ""
    return spoken


def file_command_from_speech(text):
    text = text.strip().rstrip("?.!").casefold()
    if text in {"show me what i saved today", "what did i save today"}:
        return "files today"
    for prefix, action in (
        ("open folder for ", "folder"),
        ("where is ", "locate"),
        ("find ", "locate"),
        ("show history for ", "history"),
    ):
        if text.startswith(prefix):
            filename = text[len(prefix):]
            if filename.startswith("my "):
                filename = filename[3:]
            return f"{action} {filename}"
    return text
