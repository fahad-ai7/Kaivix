# Kaivix

Kaivix is a small Python command-line assistant for quick desktop actions. It can show the time and date, open websites and applications, search Google or YouTube, save a screenshot, and tell a random joke.

## Requirements

- Python 3.8 or newer
- No third-party Python packages are required
- Some commands depend on programs installed on your computer. For example, the screenshot command uses PowerShell on Windows, `screencapture` on macOS, and `gnome-screenshot` or `scrot` on Linux.

## Run Kaivix

Clone or download this repository, open a terminal in its folder, then run:

```bash
python src/main.py
```

On some systems, use `python3 src/main.py` instead.

Type `help` inside Kaivix to see the available commands. Type `exit` to close it.

## Project layout

```
data/
  jokes.json
src/
  assistant.py
  commands.py
  main.py
```

Kaivix uses only Python's standard library. App-launching commands depend on your operating system and installed applications. Visual Studio Code must be available as `code` on your PATH. On systems without Chrome or Chromium, the `chrome` command opens your default browser.
