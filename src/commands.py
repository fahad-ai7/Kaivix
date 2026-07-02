
from datetime import datetime
import webbrowser
import subprocess
import os
import json
import random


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
    subprocess.Popen(
        r"C:\Users\Fahad Shah\AppData\Local\Programs\Microsoft VS Code\Code.exe"
    )

def open_chrome():
    subprocess.Popen(r"C:\Program Files\Google\Chrome\Application\chrome.exe")

def open_notepad():
    subprocess.Popen("notepad.exe")


def open_calculator():
    subprocess.Popen("calc.exe")


def clear_screen():
    os.system("cls")

def tell_joke():
    with open("data/jokes.json", "r") as file:
        jokes = json.load(file)

    print(random.choice(jokes))
    print(random.choice(jokes))

def shutdown_pc():

    choice = input("Are you sure? (y/n): ").lower()

    if choice == "y":
        os.system("shutdown /s /t 0")

    else:
        print("Shutdown cancelled.")

def restart_pc():

    choice = input("Are you sure? (y/n): ").lower()

    if choice == "y":
        os.system("shutdown /r /t 0")

    else:
        print("Restart cancelled.")

def google_search(query):
    url = "https://www.google.com/search?q=" + query.replace(" ", "+")
    webbrowser.open(url)

def youtube_search(query):
    webbrowser.open(
        "https://www.youtube.com/results?search_query=" +
        query.replace(" ", "+")
    )

import os
from datetime import datetime
import subprocess

def take_screenshot():
    folder = r"D:\AI_Assistent\ScreenShots"
    os.makedirs(folder, exist_ok=True)

    filename = datetime.now().strftime("screenshot_%Y-%m-%d_%H-%M-%S.png")
    path = os.path.join(folder, filename)

    # Windows native screenshot via PowerShell
    cmd = f'''
    Add-Type -AssemblyName System.Windows.Forms
    Add-Type -AssemblyName System.Drawing

    $bmp = New-Object Drawing.Bitmap([System.Windows.Forms.Screen]::PrimaryScreen.Bounds.Width,
                                    [System.Windows.Forms.Screen]::PrimaryScreen.Bounds.Height)

    $graphics = [Drawing.Graphics]::FromImage($bmp)
    $graphics.CopyFromScreen(0,0,0,0,$bmp.Size)

    $bmp.Save("{path}")
    '''

    subprocess.run(["powershell", "-Command", cmd])

    print(f"Screenshot saved: {path}")