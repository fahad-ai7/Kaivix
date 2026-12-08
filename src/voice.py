"""Capture one spoken command with the Windows speech recognizer."""

import json
import os
import subprocess


def listen(filenames=()):
    if os.name != "nt":
        print("Voice input requires Windows. You can still type a file command.")
        return ""

    script = """
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
[Console]::InputEncoding = [System.Text.UTF8Encoding]::new($false)
[string[]]$filenames = ConvertFrom-Json -InputObject ([Console]::In.ReadToEnd())
Add-Type -AssemblyName System.Speech
$recognizer = [System.Speech.Recognition.SpeechRecognitionEngine]::new()
try {
    try {
        $culture = $recognizer.RecognizerInfo.Culture

        $lookup = [System.Speech.Recognition.GrammarBuilder]::new()
        $lookup.Culture = $culture
        $lookup.Append([System.Speech.Recognition.Choices]::new([string[]]@(
            'where is', 'where did I save', 'find', 'locate',
            'show history for', 'history', 'open folder for', 'folder'
        )))
        $article = [System.Speech.Recognition.GrammarBuilder]::new()
        $article.Culture = $culture
        $article.Append([System.Speech.Recognition.Choices]::new([string[]]@('my', 'the')))
        $lookup.Append($article, 0, 1)
        if ($filenames.Count -gt 0) {
            $lookup.Append([System.Speech.Recognition.Choices]::new($filenames))
        }
        else {
            $lookup.AppendDictation()
        }
        $recognizer.LoadGrammar([System.Speech.Recognition.Grammar]::new($lookup))

        $activity = [System.Speech.Recognition.GrammarBuilder]::new()
        $activity.Culture = $culture
        $activity.Append([System.Speech.Recognition.Choices]::new([string[]]@(
            'recent files', 'files today',
            'show me what I saved today', 'what did I save today'
        )))
        $recognizer.LoadGrammar([System.Speech.Recognition.Grammar]::new($activity))
    }
    catch {
        $recognizer.UnloadAllGrammars()
        $recognizer.LoadGrammar([System.Speech.Recognition.DictationGrammar]::new())
    }
    $recognizer.EndSilenceTimeout = [TimeSpan]::FromMilliseconds(800)
    $recognizer.EndSilenceTimeoutAmbiguous = [TimeSpan]::FromMilliseconds(1200)
    $recognizer.SetInputToDefaultAudioDevice()
    [Console]::Error.WriteLine('Listening now. Say a Kaivix command.')
    $result = $recognizer.Recognize([TimeSpan]::FromSeconds(10))
    if ($null -ne $result) {
        [Console]::WriteLine($result.Text)
    }
}
finally {
    $recognizer.Dispose()
}
"""
    print("Starting the microphone...", flush=True)
    try:
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
            input=json.dumps(list(filenames)),
            stdout=subprocess.PIPE,
            encoding="utf-8",
            errors="replace",
            timeout=30,
            check=True,
        )
    except subprocess.TimeoutExpired:
        print("Voice input timed out. Type voice to try again.")
        return ""
    except (OSError, subprocess.CalledProcessError):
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
        ("where did i save ", "locate"),
        ("find ", "locate"),
        ("locate ", "locate"),
        ("show history for ", "history"),
        ("history ", "history"),
        ("folder ", "folder"),
    ):
        if text.startswith(prefix):
            filename = text[len(prefix):]
            article, _, remaining = filename.partition(" ")
            if article in {"my", "the"} and remaining:
                filename = remaining
            return f"{action} {filename}"
    return text
