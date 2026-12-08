"""Kaivix desktop interface. Run with python src/gui.py."""

from dataclasses import dataclass
from datetime import datetime
import os
from pathlib import Path
import shutil
import subprocess
import sys
from typing import Callable
from urllib.parse import urlencode

from PySide6.QtCore import QSettings, QSize, QStandardPaths, Qt, QTimer, QUrl
from PySide6.QtGui import QDesktopServices, QKeySequence, QPixmap, QShortcut
from PySide6.QtWidgets import (
    QApplication, QFrame, QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QMainWindow, QMessageBox, QPushButton, QSizePolicy, QVBoxLayout, QWidget,
)

import commands


STYLE = """
QMainWindow, QWidget#surface { background: #101312; color: #eff4ee; }
QWidget { font-family: "Segoe UI"; font-size: 14px; }
QLabel { color: #eff4ee; }
QLabel#wordmark { font-size: 32px; font-weight: 700; color: #ddf6a0; }
QLabel#subtitle, QLabel#detail { color: #afbbb2; }
QLabel#heading { font-size: 19px; font-weight: 650; }
QFrame#panel { background: #181e1b; border: 1px solid #303a33; border-radius: 14px; }
QLineEdit, QListWidget {
    background: #111614; color: #eff4ee; border: 1px solid #39463d;
    border-radius: 8px; padding: 8px; selection-background-color: #344c37;
}
QLineEdit:focus, QListWidget:focus, QPushButton:focus { border: 1px solid #b6e888; }
QListWidget::item { padding: 7px; border-radius: 5px; }
QListWidget::item:selected { color: #f1ffdf; background: #344c37; }
QScrollBar:vertical { width: 8px; background: #111614; margin: 0; }
QScrollBar::handle:vertical { min-height: 22px; border-radius: 4px; background: #526357; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
QPushButton {
    background: #28332c; color: #eff4ee; border: 1px solid #455447;
    border-radius: 7px; padding: 7px 12px;
}
QPushButton:hover { background: #34453a; }
QPushButton:disabled { background: #202723; color: #8a9b90; }
QPushButton#primary { color: #17220e; background: #ddf6a0; font-weight: 700; }
QPushButton#primary:hover { background: #ecffc4; }
QLabel#preview {
    background: #101512; color: #afbbb2; border: 1px solid #303a33; border-radius: 9px;
}
QMessageBox { background: #181e1b; }
"""


@dataclass(frozen=True)
class Action:
    key: str
    label: str
    description: str
    run: Callable[[str], None]
    hint: str = ""


def heading(text, name="heading"):
    label = QLabel(text)
    label.setObjectName(name)
    return label


def panel():
    frame = QFrame()
    frame.setObjectName("panel")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(18, 18, 18, 18)
    layout.setSpacing(11)
    return frame, layout


class Desktop(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Kaivix")
        self.resize(960, 650)
        self.setMinimumSize(760, 555)
        self.settings = QSettings("Kaivix", "Desktop")
        self.pins = self.settings.value("pinned", ["screenshot", "calculator", "vscode"], type=list)
        self.screenshot = QPixmap()
        self.screenshot_path = None
        self.actions = self.make_actions()

        surface = QWidget()
        surface.setObjectName("surface")
        self.setCentralWidget(surface)
        page = QVBoxLayout(surface)
        page.setContentsMargins(25, 20, 25, 22)
        page.setSpacing(14)
        page.addWidget(heading("Kaivix", "wordmark"))
        page.addWidget(heading("Desktop commands and screen capture", "subtitle"))

        columns = QHBoxLayout()
        columns.setSpacing(15)
        page.addLayout(columns, 1)
        left, controls = panel()
        right, results = panel()
        columns.addWidget(left, 4)
        columns.addWidget(right, 5)

        controls.addWidget(heading("Commands"))
        self.search = QLineEdit()
        self.search.setPlaceholderText("Filter commands  (Ctrl+K)")
        self.search.setAccessibleName("Filter commands")
        self.search.setClearButtonEnabled(True)
        controls.addWidget(self.search)
        self.list = QListWidget()
        self.list.setAccessibleName("Available commands")
        controls.addWidget(self.list, 1)
        self.query = QLineEdit()
        self.query.setAccessibleName("Search terms")
        self.query.hide()
        controls.addWidget(self.query)
        buttons = QHBoxLayout()
        self.pin_button = QPushButton("Pin")
        self.run_button = QPushButton("Run command")
        self.run_button.setObjectName("primary")
        buttons.addWidget(self.pin_button)
        buttons.addStretch()
        buttons.addWidget(self.run_button)
        controls.addLayout(buttons)

        results.addWidget(heading("Pinned shortcuts"))
        self.shortcuts = QListWidget()
        self.shortcuts.setAccessibleName("Pinned shortcuts")
        self.shortcuts.setMaximumHeight(116)
        results.addWidget(self.shortcuts)
        self.shortcut_button = QPushButton("Run shortcut")
        results.addWidget(self.shortcut_button, alignment=Qt.AlignmentFlag.AlignRight)
        results.addWidget(heading("Screenshot preview"))
        self.preview = QLabel("Run Take screenshot to preview a capture here.")
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setWordWrap(True)
        self.preview.setObjectName("preview")
        self.preview.setMinimumHeight(150)
        self.preview.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Expanding)
        results.addWidget(self.preview, 1)
        self.open_folder = QPushButton("Open screenshot folder")
        self.open_folder.setEnabled(False)
        results.addWidget(self.open_folder, alignment=Qt.AlignmentFlag.AlignRight)

        self.status = heading("Ready", "detail")
        self.status.setWordWrap(True)
        page.addWidget(self.status)

        self.search.textChanged.connect(self.filter_commands)
        self.search.returnPressed.connect(self.run_selected)
        self.list.currentItemChanged.connect(self.selection_changed)
        self.list.itemActivated.connect(lambda _: self.run_selected())
        self.query.returnPressed.connect(self.run_selected)
        self.run_button.clicked.connect(self.run_selected)
        self.pin_button.clicked.connect(self.toggle_pin)
        self.shortcuts.itemActivated.connect(self.run_shortcut)
        self.shortcuts.currentItemChanged.connect(self.shortcut_changed)
        self.shortcut_button.clicked.connect(lambda: self.run_shortcut(self.shortcuts.currentItem()))
        self.open_folder.clicked.connect(self.show_screenshot_folder)
        self.search_shortcut = QShortcut(QKeySequence("Ctrl+K"), self)
        self.search_shortcut.activated.connect(self.focus_search)
        self.down_shortcut = QShortcut(QKeySequence("Down"), self.search)
        self.down_shortcut.setContext(Qt.ShortcutContext.WidgetShortcut)
        self.down_shortcut.activated.connect(self.focus_command_list)
        self.filter_commands("")
        self.refresh_pins()
        self.search.setFocus()

    def make_actions(self):
        return {
            action.key: action for action in (
                Action("screenshot", "Take screenshot", "Capture the primary screen", self.capture),
                Action("calculator", "Calculator", "Launch Windows Calculator", lambda _: commands.open_calculator()),
                Action("notepad", "Notepad", "Open the Windows text editor", lambda _: commands.open_notepad()),
                Action("vscode", "Visual Studio Code", "Launch the code editor", lambda _: self.launch_editor()),
                Action("google", "Search Google", "Open search results in your browser",
                       lambda query: self.open_url("https://www.google.com/search?" + urlencode({"q": query})),
                       "Enter a Google search"),
                Action("youtube", "Search YouTube", "Find videos in your browser",
                       lambda query: self.open_url("https://www.youtube.com/results?" + urlencode({"search_query": query})),
                       "Enter a YouTube search"),
                Action("github", "GitHub", "Open GitHub in your browser", lambda _: self.open_url("https://github.com")),
                Action("linkedin", "LinkedIn", "Open LinkedIn in your browser", lambda _: self.open_url("https://linkedin.com")),
                Action("time", "Time and date", "Show the local time and date",
                       lambda _: self.status.setText(datetime.now().strftime("%A, %d %B %Y  ·  %I:%M %p"))),
                Action("restart", "Restart", "Restart the computer after confirmation", lambda _: self.power_action("Restart", "/r")),
                Action("shutdown", "Shut down", "Shut down the computer after confirmation", lambda _: self.power_action("Shut down", "/s")),
            )
        }

    def focus_search(self):
        self.search.setFocus()
        self.search.selectAll()

    def focus_command_list(self):
        if self.list.count():
            self.list.setFocus()

    def add_item(self, widget, action):
        item = QListWidgetItem(action.label)
        item.setToolTip(action.description)
        item.setData(Qt.ItemDataRole.UserRole, action.key)
        widget.addItem(item)

    def filter_commands(self, text):
        terms = text.casefold().split()
        self.list.clear()
        for action in self.actions.values():
            searchable = f"{action.key} {action.label} {action.description}".casefold()
            if all(term in searchable for term in terms):
                self.add_item(self.list, action)
        self.list.setCurrentRow(0)
        self.selection_changed(self.list.currentItem())

    def selection_changed(self, item, _previous=None):
        self.run_button.setEnabled(item is not None)
        self.pin_button.setEnabled(item is not None)
        key = item.data(Qt.ItemDataRole.UserRole) if item else None
        hint = self.actions[key].hint if key else ""
        self.query.clear()
        self.query.setPlaceholderText(hint)
        self.query.setVisible(bool(hint))
        self.pin_button.setText("Unpin" if key in self.pins else "Pin")
        if key:
            self.status.setText(self.actions[key].description)
        else:
            self.status.setText("No commands match your search.")

    def shortcut_changed(self, item, _previous=None):
        self.shortcut_button.setEnabled(item is not None)

    def refresh_pins(self):
        self.shortcuts.clear()
        for key in self.pins:
            if key in self.actions:
                self.add_item(self.shortcuts, self.actions[key])
        self.shortcuts.setCurrentRow(0)
        self.shortcut_changed(self.shortcuts.currentItem())

    def toggle_pin(self):
        item = self.list.currentItem()
        if item is None:
            return
        key = item.data(Qt.ItemDataRole.UserRole)
        if key in self.pins:
            self.pins.remove(key)
        else:
            self.pins.append(key)
        self.settings.setValue("pinned", self.pins)
        self.pin_button.setText("Unpin" if key in self.pins else "Pin")
        self.refresh_pins()

    def run_shortcut(self, item):
        if item is None:
            return
        key = item.data(Qt.ItemDataRole.UserRole)
        action = self.actions[key]
        if action.hint:
            self.search.setText(action.label)
            self.query.setFocus()
        else:
            self.run_action(action)

    def run_selected(self):
        item = self.list.currentItem()
        if item is not None:
            action = self.actions[item.data(Qt.ItemDataRole.UserRole)]
            self.run_action(action, self.query.text().strip())

    def run_action(self, action, query=""):
        if action.hint and not query:
            self.status.setText(action.hint + ".")
            self.query.setFocus()
            return
        self.status.setText(action.description + ".")
        try:
            action.run(query)
        except (OSError, RuntimeError, subprocess.SubprocessError) as error:
            self.status.setText(str(error))

    def open_url(self, url):
        if not QDesktopServices.openUrl(QUrl(url)):
            raise RuntimeError("Could not open the browser.")
        self.status.setText("Opened in your browser.")

    def launch_editor(self):
        found = shutil.which("Code.exe") or shutil.which("code")
        if not found:
            for variable, suffix in (
                ("LOCALAPPDATA", "Programs/Microsoft VS Code/Code.exe"),
                ("ProgramFiles", "Microsoft VS Code/Code.exe"),
            ):
                folder = os.environ.get(variable)
                if folder and (candidate := Path(folder) / suffix).is_file():
                    found = str(candidate)
                    break
        if not found:
            raise RuntimeError("Visual Studio Code could not be found.")
        subprocess.Popen([found])

    def power_action(self, name, argument):
        if os.name != "nt":
            raise RuntimeError("This command is available on Windows.")
        answer = QMessageBox.question(
            self, "Confirm " + name.lower(),
            f"{name} this computer now? Save your work first.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        if answer != QMessageBox.StandardButton.Yes:
            self.status.setText("Cancelled.")
            return
        subprocess.Popen(["shutdown.exe", argument, "/t", "0"])

    def capture(self, _query):
        self.status.setText("Taking screenshot…")
        self.hide()
        QTimer.singleShot(350, self.finish_capture)

    def finish_capture(self):
        try:
            screen = QApplication.primaryScreen()
            if screen is None:
                raise RuntimeError("No primary screen is available.")
            pixmap = screen.grabWindow(0)
            if pixmap.isNull():
                raise RuntimeError("Could not capture the primary screen.")
            pictures = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.PicturesLocation)
            folder = (Path(pictures) if pictures else Path.home() / "Pictures") / "Kaivix"
            folder.mkdir(parents=True, exist_ok=True)
            filename = datetime.now().strftime("screenshot_%Y-%m-%d_%H-%M-%S-%f.png")
            path = folder / filename
            if not pixmap.save(str(path), "PNG"):
                raise RuntimeError("Could not save the screenshot.")
            self.screenshot = pixmap
            self.screenshot_path = path
            self.open_folder.setEnabled(True)
            self.status.setText(f"Saved {filename} in {folder}")
        except (OSError, RuntimeError) as error:
            self.status.setText(str(error))
        finally:
            self.show()
            self.refresh_preview()

    def refresh_preview(self):
        if not self.screenshot.isNull():
            size = self.preview.contentsRect().size() - QSize(14, 14)
            self.preview.setPixmap(self.screenshot.scaled(
                size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation,
            ))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.refresh_preview()

    def show_screenshot_folder(self):
        if self.screenshot_path and not QDesktopServices.openUrl(
            QUrl.fromLocalFile(str(self.screenshot_path.parent))
        ):
            self.status.setText("Could not open the screenshot folder.")


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Kaivix")
    app.setStyleSheet(STYLE)
    window = Desktop()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
