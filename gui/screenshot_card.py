"""Карточка скриншота: превью и действия с файлом."""
import os
import subprocess

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices, QGuiApplication, QPixmap
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton

from gui.cards import card, text_label


def screenshot_card(data: dict):
    path = data["path"]
    panel, layout = card(accent="success")
    layout.addWidget(text_label("Скриншот готов", "cardTitle"))

    image = QPixmap(path)
    if image.isNull():
        layout.addWidget(text_label(f"Не удалось показать файл: {path}"))
        return panel

    preview = QLabel()
    preview.setPixmap(image.scaled(
        360, 220, Qt.AspectRatioMode.KeepAspectRatio,
        Qt.TransformationMode.SmoothTransformation,
    ))
    layout.addWidget(preview)
    layout.addWidget(text_label(
        f"{os.path.basename(path)}, {data['w']}×{data['h']}", "hint"
    ))

    def show_in_folder():
        if os.name == "nt":
            subprocess.Popen(["explorer", "/select,", os.path.normpath(path)])
        else:
            QDesktopServices.openUrl(QUrl.fromLocalFile(os.path.dirname(path)))

    row = QHBoxLayout()
    for title, action in (
        ("Открыть", lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(path))),
        ("В папке", show_in_folder),
        ("Копировать", lambda: QGuiApplication.clipboard().setPixmap(QPixmap(path))),
    ):
        button = QPushButton(title)
        button.clicked.connect(lambda _=False, a=action: a())
        row.addWidget(button)
    layout.addLayout(row)
    return panel
