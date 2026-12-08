import argparse
from sqlite3 import Error as DatabaseError

from assistant import Assistant
from file_history import watch


def main():
    parser = argparse.ArgumentParser(description="Kaivix desktop assistant")
    parser.add_argument("--watch", metavar="FOLDER", help="record file activity in this folder")
    args = parser.parse_args()
    if args.watch is None:
        Assistant().run()
        return

    try:
        watch(args.watch)
    except KeyboardInterrupt:
        print("\nStopped watching.")
    except (DatabaseError, OSError, ValueError) as error:
        parser.exit(1, f"Could not start file history: {error}\n")


if __name__ == "__main__":
    main()
