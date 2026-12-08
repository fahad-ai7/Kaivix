from datetime import datetime
import json
import os
from pathlib import Path
import random
import shutil
import subprocess
import sys
import webbrowser
from urllib.parse import quote_plus


def show_time():
    print(datetime.now().strftime("%I:%M %p"))


def show_date():
    print(datetime.now().strftime("%d %B %Y"))


def show_day():
    print(datetime.now().strftime("%A"))


def say_hello():
    print("KAIVIX: Hello, Fahad!")


def open_google():
    webbrowser.open("https://google.com")


def open_youtube():
    webbrowser.open("https://youtube.com")


def open_github():
    webbrowser.open("https://github.com")


def open_linkedin():
    webbrowser.open("https://linkedin.com")


def open_vscode():
    editor = shutil.which("code")
    if editor is None:
        print("Visual Studio Code was not found. Install it or add 'code' to PATH.")
        return

    try:
        subprocess.Popen([editor])
    except OSError as error:
        print(f"Could not open Visual Studio Code: {error}")


def open_chrome():
    candidates = ("chrome", "google-chrome", "google-chrome-stable", "chromium", "chromium-browser")
    browser = next((shutil.which(name) for name in candidates if shutil.which(name)), None)
    if browser is None:
        print("Chrome or Chromium was not found. Opening your default browser instead.")
        webbrowser.open("https://google.com")
        return

    try:
        subprocess.Popen([browser])
    except OSError as error:
        print(f"Could not open Chrome: {error}")


def open_notepad():
    if sys.platform == "win32":
        subprocess.Popen(["notepad.exe"])
    else:
        print("Notepad is available on Windows. Use a text editor installed on your system.")


def open_calculator():
    if sys.platform == "win32":
        subprocess.Popen(["calc.exe"])
        return

    candidates = ("gnome-calculator", "kcalc", " 계산기")
    calculator = next((shutil.which(name) for name in candidates if shutil.which(name)), None)
    if calculator is None:
        print("No supported calculator app was found.")
        return

    subprocess.Popen([calculator])


def clear_screen():
    os.system("cls" if os.name == "nt" else "clear")


def tell_joke():
    jokes_path = Path(__file__).resolve().parent.parent / "data" / "jokes.json"
    try:
        with jokes_path.open("r", encoding="utf-8") as file:
            jokes = json.load(file)
    except (OSError, json.JSONDecodeError) as error:
        print(f"Could not load jokes: {error}")
        return

    if jokes:
        print(random.choice(jokes))
    else:
        print("No jokes are available yet.")


def shutdown_pc():
    choice = input("Are you sure? (y/n): ").lower()
    if choice == "y":
        if os.name == "nt":
            os.system("shutdown /s /t 0")
        else:
            print("Shutdown is currently supported on Windows only.")
    else:
        print("Shutdown cancelled.")


def restart_pc():
    choice = input("Are you sure? (y/n): ").lower()
    if choice == "y":
        if os.name == "nt":
            os.system("shutdown /r /t 0")
        else:
            print("Restart is currently supported on Windows only.")
    else:
        print("Restart cancelled.")


def google_search(query):
    webbrowser.open("https://www.google.com/search?q=" + quote_plus(query))


def youtube_search(query):
    webbrowser.open("https://www.youtube.com/results?search_query=" + quote_plus(query))


def take_screenshot():
    screenshots_dir = Path.home() / "Pictures" / "Kaivix" / "Screenshots"
    screenshots_dir.mkdir(parents=True, exist_ok=True)
    filename = datetime.now().strftime("screenshot_%Y-%m-%d_%H-%M-%S.png")
    path = screenshots_dir / filename

    if sys.platform == "win32":
        escaped_path = str(path).replace("'", "''")
        script = f"""
        Add-Type -AssemblyName System.Windows.Forms
        Add-Type -AssemblyName System.Drawing
        $bounds = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
        $bitmap = New-Object Drawing.Bitmap($bounds.Width, $bounds.Height)
        $graphics = [Drawing.Graphics]::FromImage($bitmap)
        $graphics.CopyFromScreen($bounds.Location, [Drawing.Point]::Empty, $bounds.Size)
        $bitmap.Save('{escaped_path}')
        $graphics.Dispose()
        $bitmap.Dispose()
        """
        command = ["powershell", "-NoProfile", "-Command", script]
    elif sys.platform == "darwin":
        command = ["screencapture", "-x", str(path)]
    else:
        screenshot_tool = next(
            (shutil.which(name) for name in ("gnome-screenshot", "scrot") if shutil.which(name)),
            None,
        )
        if screenshot_tool is None:
            print("Install gnome-screenshot or scrot to use screenshots on Linux.")
            return
        command = [screenshot_tool, "-f", str(path)] if "gnome-screenshot" in screenshot_tool else [screenshot_tool, str(path)]

    try:
        subprocess.run(command, check=True, capture_output=True, text=True)
    except (OSError, subprocess.CalledProcessError) as error:
        print(f"Could not take a screenshot: {error}")
        return

    print(f"Screenshot saved: {path}")
