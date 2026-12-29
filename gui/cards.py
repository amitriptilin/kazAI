"""Карточки ответов и анимация их появления."""
from PySide6.QtCore import Qt, QPropertyAnimation, QEasingCurve, QParallelAnimationGroup
from PySide6.QtWidgets import (QGraphicsOpacityEffect, QHBoxLayout, QLabel,
                               QProgressBar, QSizePolicy, QVBoxLayout)

from gui.glass import GlassPanel

TITLES = {"success": "Выполнено", "warning": "Не выполнено", "error": "Ошибка"}


def text_label(text, name=""):
    label = QLabel(text)
    label.setObjectName(name)
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setWordWrap(True)
    return label


def card(accent=None, tint=18, width=460):
    panel = GlassPanel(radius=20, tint=tint, accent=accent)
    panel.setMaximumWidth(width)
    panel.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Minimum)
    layout = QVBoxLayout(panel)
    layout.setContentsMargins(17, 11, 17, 11)
    return panel, layout


def result_card(text, state, seconds):
    panel, layout = card(accent=state)
    layout.addWidget(text_label(text))
    took = f"{seconds * 1000:.0f} мс" if seconds < 1 else f"{seconds:.1f} с"
    layout.addWidget(text_label(f"{TITLES[state]} за {took}", "hint"))
    return panel


def system_card(data, seconds):
    panel, layout = card(accent="success")
    panel.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum)
    panel.setMinimumWidth(360)
    layout.addWidget(text_label("Состояние ПК", "cardTitle"))

    def row(name, percent, detail):
        head = QHBoxLayout()
        head.addWidget(text_label(name))
        head.addStretch()
        head.addWidget(QLabel(detail))
        layout.addLayout(head)
        if percent is None:
            return
        bar = QProgressBar()
        bar.setRange(0, 100)
        bar.setValue(round(percent))
        bar.setTextVisible(False)
        bar.setFixedHeight(8)
        bar.setProperty("hot", percent >= 85)
        layout.addWidget(bar)

    cpu = data.get("cpu_percent")
    row("Процессор", cpu, "нет данных" if cpu is None else f"{cpu:.0f}%")

    for name, total, used in (
        ("Память", data.get("ram_total_mb"), data.get("ram_used_mb")),
        ("Видеопамять", data.get("vram_total_mb"),
         None if data.get("vram_free_mb") is None or not data.get("vram_total_mb")
         else data["vram_total_mb"] - data["vram_free_mb"]),
    ):
        if total and used is not None:
            row(name, used / total * 100,
                f"{used / 1024:.1f} из {total / 1024:.1f} ГБ")
        else:
            row(name, None, "нет данных")

    layout.addWidget(text_label(f"Собрано за {seconds:.1f} с", "hint"))
    return panel


def animate_in(widget):
    """Сообщение проявляется и раздвигает место под себя."""
    effect = QGraphicsOpacityEffect(widget)
    widget.setGraphicsEffect(effect)
    group = QParallelAnimationGroup(widget)
    height = widget.sizeHint().height() + 30

    for target, prop, end in ((effect, b"opacity", 1.0),
                              (widget, b"maximumHeight", height)):
        animation = QPropertyAnimation(target, prop)
        animation.setDuration(260)
        animation.setStartValue(0 * end)
        animation.setEndValue(end)
        animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        group.addAnimation(animation)

    def finish():
        widget.setGraphicsEffect(None)
        widget.setMaximumHeight(16777215)

    group.finished.connect(finish)
    widget.setMaximumHeight(0)
    group.start()
