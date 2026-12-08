"""Track file paths and observation times in folders the user selects."""

from collections import defaultdict
from contextlib import closing, contextmanager
from datetime import datetime, timezone
import os
from pathlib import Path
import re
import sqlite3
import stat
from time import sleep


def database_path():
    local_data = os.environ.get("LOCALAPPDATA")
    base = Path(local_data) if local_data else Path.home() / ".local" / "share"
    return base / "Kaivix" / "file-history.sqlite3"


@contextmanager
def database():
    path = database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path, timeout=15)) as connection, connection:
        connection.row_factory = sqlite3.Row
        connection.executescript("""
            CREATE TABLE IF NOT EXISTS files (
                id INTEGER PRIMARY KEY,
                root TEXT NOT NULL,
                path TEXT NOT NULL,
                identity TEXT,
                modified_ns INTEGER NOT NULL,
                size INTEGER NOT NULL
            );
            CREATE UNIQUE INDEX IF NOT EXISTS current_paths
                ON files(root, path) WHERE identity IS NOT NULL;
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY,
                file_id INTEGER NOT NULL REFERENCES files(id),
                action TEXT NOT NULL,
                path TEXT NOT NULL,
                old_path TEXT,
                observed_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS file_events ON events(file_id, id);
        """)
        yield connection


def snapshot(root):
    def raise_scan_error(error):
        raise error

    def regular_entry(path):
        try:
            entry = path.lstat()
        except FileNotFoundError:
            return None
        if stat.S_ISLNK(entry.st_mode) or (
            getattr(entry, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
        ):
            return None
        return entry

    ledger = database_path().resolve()
    excluded = {ledger, *(ledger.with_name(ledger.name + suffix) for suffix in ("-journal", "-wal", "-shm"))}
    paths = {}
    for directory, folders, filenames in os.walk(root, onerror=raise_scan_error):
        folder = Path(directory)
        folders[:] = [name for name in folders if regular_entry(folder / name)]
        for name in filenames:
            path = folder / name
            if path in excluded:
                continue
            entry = regular_entry(path)
            if entry and stat.S_ISREG(entry.st_mode):
                # A zero inode cannot identify a file across different paths.
                identity = f"{entry.st_dev}:{entry.st_ino}" if entry.st_ino else ""
                paths[str(path)] = (identity, entry.st_mtime_ns, entry.st_size)
    return paths


def record_snapshot(connection, root):
    connection.execute("BEGIN IMMEDIATE")
    current = snapshot(root)
    previous = {
        row["path"]: row
        for row in connection.execute(
            "SELECT * FROM files WHERE root = ? AND identity IS NOT NULL", (str(root),)
        )
    }
    observed_at = datetime.now(timezone.utc).isoformat(timespec="microseconds")

    def record(file_id, action, path, old_path=None):
        connection.execute(
            "INSERT INTO events (file_id, action, path, old_path, observed_at) VALUES (?, ?, ?, ?, ?)",
            (file_id, action, path, old_path, observed_at),
        )

    removed = previous.keys() - current.keys()
    added = current.keys() - previous.keys()
    old_locations = defaultdict(list)
    new_locations = defaultdict(list)
    for path, row in previous.items():
        old_locations[row["identity"]].append(path)
    for path, (identity, _, _) in current.items():
        new_locations[identity].append(path)

    for old_path in sorted(removed):
        row = previous[old_path]
        identity = row["identity"]
        matches = new_locations[identity]
        if identity and len(old_locations[identity]) == len(matches) == 1 and matches[0] in added:
            new_path = matches[0]
            connection.execute(
                "UPDATE files SET path = ?, identity = ?, modified_ns = ?, size = ? WHERE id = ?",
                (new_path, *current[new_path], row["id"]),
            )
            action = "Renamed" if Path(new_path).parent == Path(old_path).parent else "Moved"
            record(row["id"], action, new_path, old_path)
            added.remove(new_path)
        else:
            connection.execute("UPDATE files SET identity = NULL WHERE id = ?", (row["id"],))
            record(row["id"], "No longer seen", old_path)

    for path in sorted(added):
        cursor = connection.execute(
            "INSERT INTO files (root, path, identity, modified_ns, size) VALUES (?, ?, ?, ?, ?)",
            (str(root), path, *current[path]),
        )
        record(cursor.lastrowid, "First seen", path)

    for path in sorted(current.keys() & previous.keys()):
        row = previous[path]
        if current[path] != (row["identity"], row["modified_ns"], row["size"]):
            connection.execute(
                "UPDATE files SET identity = ?, modified_ns = ?, size = ? WHERE id = ?",
                (*current[path], row["id"]),
            )
            record(row["id"], "Updated", path)


def watch(folder):
    root = Path(folder).expanduser().resolve(strict=True)
    if not root.is_dir():
        raise ValueError(f"Choose a folder to watch: {root}")
    print(f"Watching {root} and its subfolders. Press Ctrl+C to stop.", flush=True)
    while True:
        try:
            with database() as connection:
                record_snapshot(connection, root)
        except OSError as error:
            print(f"Could not scan the folder: {error}", flush=True)
        sleep(2)


def normalized_name(text):
    return " ".join(
        part for part in re.findall(r"[^\W_]+", text.casefold()) if part != "dot"
    )


def recent_spoken_names():
    names = {}
    with database() as connection:
        for event in connection.execute(
            "SELECT path FROM events GROUP BY path ORDER BY MAX(id) DESC LIMIT 300"
        ):
            filename = Path(event["path"])
            for name in (normalized_name(filename.stem), normalized_name(filename.name)):
                if name and len(name) <= 100 and any(letter.isalpha() for letter in name):
                    names[name] = None
            if len(names) >= 150:
                break
    return list(names)[:150]


def find_history(connection, phrase):
    query = normalized_name(phrase)
    if not query:
        return []
    matches = {}
    for row in connection.execute(
        "SELECT DISTINCT file_id, path FROM events ORDER BY file_id DESC"
    ):
        if f" {query} " in f" {normalized_name(Path(row['path']).name)} ":
            matches[row["file_id"]] = None
    return list(matches)


def print_event(event):
    timestamp = datetime.fromisoformat(event["observed_at"]).astimezone()
    path = event["path"]
    if event["old_path"]:
        path = f'{event["old_path"]} -> {path}'
    print(f'{timestamp:%Y-%m-%d %H:%M:%S}  {event["action"]}: {path}')


def handle_file_command(command):
    action, separator, phrase = command.partition(" ")
    list_commands = {"recent files", "files today"}
    if command not in list_commands and (not separator or action not in {"history", "locate", "folder"}):
        return False
    with database() as connection:
        if command in list_commands:
            if command == "recent files":
                events = list(connection.execute("SELECT * FROM events ORDER BY id DESC LIMIT 10"))
            else:
                midnight = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
                since = midnight.astimezone(timezone.utc).isoformat(timespec="microseconds")
                events = list(connection.execute(
                    "SELECT * FROM events WHERE observed_at >= ? "
                    "AND action IN ('First seen', 'Updated') ORDER BY id DESC LIMIT 20",
                    (since,),
                ))
            for event in events:
                print_event(event)
            if not events:
                print("No matching file activity recorded.")
            return True

        matches = find_history(connection, phrase)
        if action == "folder" and len(matches) > 1:
            print("Several files match. Use locate to see the results, then give a more specific filename.")
            return True
        if not matches:
            print(f'No recorded files match "{phrase}".')
        for file_id in matches:
            row = connection.execute(
                "SELECT path, identity FROM files WHERE id = ?", (file_id,)
            ).fetchone()
            available = row["identity"] is not None and Path(row["path"]).is_file()
            print(f'{("Current path" if available else "Last known path")}: {row["path"]}')
            if action == "folder":
                if not available:
                    print("Kaivix could not find this file at its recorded path.")
                elif os.name == "nt":
                    os.startfile(str(Path(row["path"]).parent))
                else:
                    print("Opening the folder is available on Windows.")
            if action == "history":
                for event in connection.execute(
                    "SELECT * FROM events WHERE file_id = ? ORDER BY id", (file_id,)
                ):
                    print_event(event)
    return True
