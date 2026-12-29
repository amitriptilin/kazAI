"""Список приложений: значки, поиск, избранное, отметка о запуске."""
import os
import threading
from pathlib import Path

from PySide6.QtCore import Qt, QFileInfo, QSettings, QSize, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (QFileIconProvider, QHBoxLayout, QLineEdit,
                               QListWidget, QListWidgetItem, QPushButton,
                               QVBoxLayout, QWidget)

import app_launcher
import window_control


def shortcuts() -> dict:
    found = {}
    for root in ("%ProgramData%", "%APPDATA%"):
        folder = Path(os.path.expandvars(root)) / "Microsoft/Windows/Start Menu"
        if folder.exists():
            for link in folder.rglob("*.lnk"):
                found[app_launcher.normalize(link.stem)] = str(link)
    return found


def letter_icon(name: str) -> QIcon:
    pixmap = QPixmap(32, 32)
    pixmap.fill(Qt.GlobalColor.transparent)
    p = QPainter(pixmap)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor.fromHsv(sum(map(ord, name)) % 360, 120, 210))
    p.drawRoundedRect(0, 0, 32, 32, 9, 9)
    p.setPen(QColor("white"))
    p.setFont(QFont("Nunito Sans", 13, QFont.Weight.Bold))
    p.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, name[:1].upper())
    p.end()
    return QIcon(pixmap)


class AppsPage(QWidget):
    loaded = Signal(list, list, str)  # приложения, окна, ошибка

    def __init__(self, launch):
        super().__init__()
        self.launch = launch
        self.apps, self.windows, self.links = [], [], {}
        self.store = QSettings("kazAI", "kazAI")

        layout = QVBoxLayout(self)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Поиск приложения")
        self.search.textChanged.connect(self.render)
        layout.addWidget(self.search)
        self.list = QListWidget()
        self.list.setIconSize(QSize(28, 28))
        self.list.itemDoubleClicked.connect(lambda _: self.open_current())
        layout.addWidget(self.list, 1)

        row = QHBoxLayout()
        for text, action in (("Открыть", self.open_current),
                             ("★ В избранное / убрать", self.toggle_favorite),
                             ("Обновить", self.refresh)):
            button = QPushButton(text)
            button.clicked.connect(action)
            row.addWidget(button)
        layout.addLayout(row)
        self.loaded.connect(self.on_loaded)
        # Отметки «запущено» обновляются, только пока страница видна
        self.timer = QTimer(self)
        self.timer.setInterval(3000)
        self.timer.timeout.connect(self.update_status)

    def showEvent(self, event):
        self.timer.start()

    def hideEvent(self, event):
        self.timer.stop()

    def label(self, name):
        text = ("★ " if name in self.favorites() else "") + name
        if window_control.match(name, self.windows):
            text += "   ● запущено"
        return text

    def update_status(self):
        """Меняет только подписи: выделение и прокрутка сохраняются."""
        try:
            self.windows = window_control.list_windows()
        except (OSError, AttributeError):
            return
        for row in range(self.list.count()):
            item = self.list.item(row)
            name = item.data(Qt.ItemDataRole.UserRole)
            if name:
                item.setText(self.label(name))

    def favorites(self) -> list:
        return self.store.value("favorites", [], type=list)

    def refresh(self):
        self.list.clear()
        self.list.addItem("Загружаю список…")
        threading.Thread(target=self.load, daemon=True).start()

    def load(self):
        """Фоновый поток: PowerShell отвечает не мгновенно."""
        try:
            apps = [a for a in app_launcher.installed_apps()
                    if app_launcher.is_safe(a)]
            self.loaded.emit(apps, window_control.list_windows(), "")
        except Exception as error:
            self.loaded.emit([], [], str(error))

    def on_loaded(self, apps, windows, error):
        self.apps, self.windows = apps, windows
        self.links = shortcuts()
        self.render()
        if error:
            self.list.addItem(f"Не удалось получить список: {error}")

    def icon(self, name):
        link = self.links.get(app_launcher.normalize(name))
        if link:
            return QFileIconProvider().icon(QFileInfo(link))
        return letter_icon(name)

    def render(self):
        self.list.clear()
        favorites = self.favorites()
        query = app_launcher.normalize(self.search.text())
        names = sorted({a["Name"] for a in self.apps},
                       key=lambda n: (n not in favorites, n.casefold()))
        for name in names:
            if query not in app_launcher.normalize(name):
                continue
            item = QListWidgetItem(self.icon(name), self.label(name))
            item.setData(Qt.ItemDataRole.UserRole, name)
            self.list.addItem(item)

    def current(self):
        item = self.list.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def open_current(self):
        if self.current():
            self.launch(self.current())

    def toggle_favorite(self):
        name = self.current()
        if not name:
            return
        favorites = self.favorites()
        if name in favorites:
            favorites.remove(name)
        else:
            favorites.append(name)
        self.store.setValue("favorites", favorites)
        self.render()
