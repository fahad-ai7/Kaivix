from commands import *
from commands import take_screenshot


class Assistant:

    def run(self):

        print(""" 
╔══════════════════════════════════════╗
║          KAIVIX v1.0                 ║
╚══════════════════════════════════════╝
              """)

        while True:
            
            command = input("\nYou: ").lower().strip()

            if command == "hello":
                say_hello()

            elif command == "time":
                show_time()

            elif command == "date":
                show_date()

            elif command == "day":
                show_day()

            elif command.startswith("search "):

                query = command[7:]
                google_search(query)

            elif command == "google":
                open_google()
            
            elif command.startswith("play "):
                query = command[5:]
                youtube_search(query)
            
            elif command == "youtube":
                open_youtube()

            elif command == "github":
                open_github()

            elif command == "linkedin":
                open_linkedin()

            elif command == "notepad":
                open_notepad()

            elif command == "calculator":
                open_calculator()

            elif command == "clear":
                clear_screen()

            elif command == "joke":
                tell_joke()

            elif command == "screenshot":
                take_screenshot()

            elif command == "help":

                print("""
╔══════════════════════════════════════╗
║           KAIVIX v1.0                ║
╚══════════════════════════════════════╝

BASIC
──────────────────────────────────────
hello          Greet the user
help           Show this menu
clear          Clear the terminal
exit           Close KAIVIX

 WEB
──────────────────────────────────────
google         Open Google
youtube        Open YouTube
github         Open GitHub
linkedin       Open LinkedIn

 MEDIA
──────────────────────────────────────
play <song>    Search and play on YouTube

 APPLICATIONS
──────────────────────────────────────
chrome         Open Google Chrome
vscode         Open Visual Studio Code
notepad        Open Notepad
calculator     Open Calculator

 SYSTEM
──────────────────────────────────────
time           Show current time
date           Show today's date
day            Show current day
screenshot     Save a screenshot
shutdown       Shutdown PC
restart        Restart PC

 FUN
──────────────────────────────────────
joke           Tell a random joke
                      
──────────────────────────────────────
Type a command and press Enter.
""")

            elif command == "exit":
                print("Goodbye!")
                break

            elif command == "chrome":
                open_chrome()

            elif command == "vscode":
                open_vscode()

            elif command == "shutdown":
                shutdown_pc()

            elif command == "restart":
                restart_pc()

            else:
                print("Unknown command.")
            