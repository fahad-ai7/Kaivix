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

## File history and voice preview

1. Start the watcher in one terminal. Choose the folder Kaivix has permission to read and include the subfolders you want to track.

   ```powershell
   python src/main.py --watch "$HOME\Documents"
   ```

2. In a second terminal, run `python src/main.py`. Try `recent files`, `files today`, `locate report`, `history report`, or `folder report` to open the containing folder on Windows. You can search by a previous filename after a tracked rename.
3. On Windows, type `voice` in Kaivix, wait for “Listening now,” and say “Where is report?”, “Show history for report,” “Open folder for report,” or “Show me what I saved today.” Kaivix listens for names from recent file history. Use `voice free` to say a name outside that list. Voice requires a microphone, Windows PowerShell, and an installed Windows speech recognizer that supports dictation.

To try the demo, choose a folder with a subfolder. Start the watcher, create a file named `report.txt`, rename it, and move it into the subfolder. Give the watcher a few seconds between actions. Ask for the history of `report` to see both paths and the time Kaivix detected each change.

Kaivix scans the selected folder every two seconds while the watcher runs. It records the first time it sees a file, including files already in the folder on the first scan. Short-lived changes between scans can be missed. Moves and renames can be linked when the filesystem provides a stable file ID and both paths are inside the same watched folder. A file deleted or moved outside the watched folder appears as “No longer seen.” After a restart, the watcher records the differences it can see since the previous scan.

The SQLite ledger stores paths and observation times locally at `%LOCALAPPDATA%\Kaivix\file-history.sqlite3` on Windows. The watcher reads file metadata and skips symbolic links and Windows reparse points. The microphone listens for one command at a time when you type `voice`.
