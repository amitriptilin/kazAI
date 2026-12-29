"""Настройки внутри главного окна: тема, прозрачность, поведение окна."""
from PySide6.QtCore import Qt, QSettings
from PySide6.QtWidgets import (QButtonGroup, QCheckBox, QHBoxLayout, QLabel,
                               QPushButton, QSlider, QVBoxLayout, QWidget)

THEMES = {
    "Лагуна": ((43, 196, 201), (123, 108, 255), (255, 122, 182), (52, 120, 255)),
    "Закат": ((255, 140, 90), (214, 80, 160), (255, 190, 90), (110, 70, 200)),
    "Графит": ((110, 130, 165), (80, 90, 120), (130, 140, 160), (60, 80, 110)),
}
DEFAULTS = {"theme": "Лагуна", "opacity": 100, "on_top": False,
            "to_tray": True, "animations": True}


def load():
    store = QSettings("kazAI", "kazAI")
    prefs = {key: store.value(key, value, type=type(value))
             for key, value in DEFAULTS.items()}
    if prefs["theme"] not in THEMES:
        prefs["theme"] = DEFAULTS["theme"]
    return prefs


class SettingsPanel(QWidget):
    def __init__(self, prefs, apply, close):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 20, 40, 20)
        layout.setSpacing(14)
        layout.addStretch()

        def changed(key, value):
            prefs[key] = value
            QSettings("kazAI", "kazAI").setValue(key, value)
            apply()

        title = QLabel("Настройки")
        title.setObjectName("hello")
        layout.addWidget(title)

        themes = QHBoxLayout()
        group = QButtonGroup(self)
        for name in THEMES:
            button = QPushButton(name)
            button.setCheckable(True)
            button.setChecked(name == prefs["theme"])
            button.clicked.connect(lambda _=False, n=name: changed("theme", n))
            group.addButton(button)
            themes.addWidget(button)
        layout.addLayout(themes)

        layout.addWidget(QLabel("Непрозрачность окна"))
        opacity = QSlider(Qt.Orientation.Horizontal)
        opacity.setRange(60, 100)
        opacity.setValue(prefs["opacity"])
        opacity.valueChanged.connect(lambda v: changed("opacity", v))
        layout.addWidget(opacity)

        for key, text in (("on_top", "Поверх всех окон"),
                          ("to_tray", "Крестик прячет в трей"),
                          ("animations", "Анимация сообщений")):
            box = QCheckBox(text)
            box.setChecked(prefs[key])
            box.toggled.connect(lambda v, k=key: changed(k, v))
            layout.addWidget(box)

        done = QPushButton("Закрыть настройки")
        done.clicked.connect(close)
        layout.addWidget(done)
        layout.addStretch()
