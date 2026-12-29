from PySide6.QtCore import Qt, QTimer, QPoint
from PySide6.QtGui import (
    QColor,
    QPainter,
    QIcon,
    QPixmap,
)
from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QFrame,
    QLabel,
    QPushButton,
    QLineEdit,
    QHBoxLayout,
    QVBoxLayout,
    QScrollArea,
    QSizePolicy,
    QApplication,
    QStackedWidget,
    QSizeGrip,
    QSystemTrayIcon,
    QMenu,
)

from executor import handle_command
from gui import settings
from gui.apps_page import AppsPage
from gui.command_worker import CommandWorker
from gui.cards import animate_in, card, result_card, system_card, text_label
from gui.screenshot_card import screenshot_card
from gui.glass import Backdrop, Droplet, GlassPanel
from gui.styles import APP_STYLE

CHIPS = (
    ("Состояние ПК", "покажи состояние системы"),
    ("Скриншот", "сделай скриншот"),
    ("Без звука", "выключи звук"),
    ("Пауза", "останови музыку"),
)


def make_icon():
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(95, 135, 245))
    painter.drawEllipse(4, 4, 56, 56)
    painter.end()
    return QIcon(pixmap)


class TitleBar(QFrame):
    def __init__(self, parent):
        super().__init__(parent)
        self.parent_window = parent
        self.drag_position = None

        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 0, 0, 0)

        brand = QLabel("kazAI")
        brand.setObjectName("brand")
        layout.addWidget(brand)
        layout.addStretch()

        new_chat = QPushButton("Новая беседа")
        new_chat.clicked.connect(parent.clear_chat)
        layout.addWidget(new_chat)

        apps = QPushButton("Приложения")
        apps.clicked.connect(parent.toggle_apps)
        layout.addWidget(apps)

        gear = QPushButton("⚙")
        gear.setObjectName("round")
        gear.setToolTip("Настройки")
        gear.clicked.connect(parent.toggle_settings)
        layout.addWidget(gear)

        for text, action in (("—", parent.showMinimized), ("×", parent.close)):
            button = QPushButton(text)
            button.setObjectName("round")
            button.clicked.connect(action)
            layout.addWidget(button)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_position = (
                event.globalPosition().toPoint()
                - self.parent_window.frameGeometry().topLeft()
            )

    def mouseMoveEvent(self, event):
        if (
            self.drag_position is not None
            and event.buttons() & Qt.MouseButton.LeftButton
        ):
            self.parent_window.move(
                event.globalPosition().toPoint() - self.drag_position
            )

    def mouseReleaseEvent(self, event):
        self.drag_position = None


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("kazAI")
        self.setMinimumSize(560, 620)
        self.resize(720, 760)

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Window
        )
        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground
        )

        self.setStyleSheet(APP_STYLE)

        self.prefs = settings.load()
        self.create_interface()

        self.worker = CommandWorker(handle_command, self)
        self.worker.finished.connect(self.show_result)
        self.worker.changed.connect(self.update_status)
        QApplication.instance().aboutToQuit.connect(self.worker.shutdown)
        self.create_tray()
        self.apply_settings()

    def create_interface(self):
        backdrop = Backdrop()
        self.backdrop = backdrop
        self.setCentralWidget(backdrop)

        layout = QVBoxLayout(backdrop)
        layout.setContentsMargins(20, 18, 20, 14)
        layout.setSpacing(12)
        layout.addWidget(TitleBar(self))

        # Приветствие видно, пока чат пуст
        self.hero = QWidget()
        hero = QVBoxLayout(self.hero)
        hero.addStretch()
        self.orb = Droplet()
        hero.addWidget(self.orb)
        for text, name in (("Что сделать?", "hello"),
                           ("Напиши команду или выбери готовую", "hint")):
            label = QLabel(text)
            label.setObjectName(name)
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            hero.addWidget(label)
        hero.addStretch()
        self.stack = QStackedWidget()
        self.stack.addWidget(self.hero)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self.scroll.viewport().setAutoFillBackground(False)
        chat = QWidget()
        chat.setObjectName("chat")
        self.chat_layout = QVBoxLayout(chat)
        self.chat_layout.addStretch()
        self.scroll.setWidget(chat)
        chat.setAutoFillBackground(False)
        self.settings_panel = settings.SettingsPanel(
            self.prefs, self.apply_settings, self.toggle_settings
        )
        self.settings_open = False
        self.apps_open = False
        self.apps_page = AppsPage(self.launch_app)
        self.stack.addWidget(self.apps_page)
        self.stack.addWidget(self.scroll)
        self.stack.addWidget(self.settings_panel)
        layout.addWidget(self.stack, 1)

        chips = QHBoxLayout()
        chips.addStretch()
        for title, command in CHIPS:
            chip = QPushButton(title)
            chip.clicked.connect(
                lambda _=False, c=command: self.run_command(c)
            )
            chips.addWidget(chip)
        chips.addStretch()
        layout.addLayout(chips)

        status = QHBoxLayout()
        status.addStretch()
        self.mini_orb = Droplet(height=34)
        self.mini_orb.setFixedWidth(34)
        self.status_label = QLabel("Готов к командам")
        self.status_label.setObjectName("hint")
        self.status_label.setTextFormat(Qt.TextFormat.PlainText)
        status.addWidget(self.mini_orb)
        status.addWidget(self.status_label)
        self.cancel_button = QPushButton("Отменить очередь")
        self.cancel_button.clicked.connect(self.cancel_queue)
        self.cancel_button.hide()
        status.addWidget(self.cancel_button)
        status.addStretch()
        layout.addLayout(status)

        bar = GlassPanel(radius=30, tint=30)
        row = QHBoxLayout(bar)
        row.setContentsMargins(14, 8, 8, 8)
        self.message_input = QLineEdit()
        self.message_input.setPlaceholderText("Например: сделай громкость 40")
        self.message_input.returnPressed.connect(self.send_message)
        send = QPushButton("Отправить")
        send.setObjectName("send")
        send.clicked.connect(self.send_message)
        row.addWidget(self.message_input, 1)
        row.addWidget(send)
        layout.addWidget(bar)
        self.message_input.setFocus()

        layout.addWidget(QSizeGrip(self), 0, Qt.AlignmentFlag.AlignRight)

    def add_message(self, message, is_user):
        bubble, layout = card(tint=52 if is_user else 18)
        layout.addWidget(text_label(message))
        self.add_card(bubble, is_user)

    def add_card(self, widget, is_user=False):
        row = QHBoxLayout()
        if is_user:
            row.addStretch()
        row.addWidget(widget)
        if not is_user:
            row.addStretch()

        self.chat_layout.insertLayout(self.chat_layout.count() - 1, row)
        self.show_content()

        if self.prefs["animations"]:
            animate_in(widget)

        bar = self.scroll.verticalScrollBar()
        QTimer.singleShot(300, lambda: bar.setValue(bar.maximum()))

    def send_message(self):
        message = self.message_input.text().strip()

        if not message:
            return

        self.message_input.clear()
        self.run_command(message)

    def run_command(self, message):
        self.settings_open = self.apps_open = False
        self.add_message(message, True)

        if not self.worker.submit(message):
            self.add_card(result_card(
                "Очередь заполнена, подожди немного.", "warning", 0
            ))

    def show_result(self, result):
        if result.data and "choices" in result.data:
            panel, layout = card(accent="warning")
            layout.addWidget(text_label(result.message))
            for name in result.data["choices"]:
                button = QPushButton(name)
                button.setIcon(self.apps_page.icon(name))
                button.clicked.connect(
                    lambda _=False, n=name: self.launch_app(n)
                )
                layout.addWidget(button)
            self.add_card(panel)
        elif result.intent == "take_screenshot" and result.data:
            self.add_card(screenshot_card(result.data))
        elif result.intent == "system_info" and result.data:
            self.add_card(system_card(result.data, result.seconds))
        else:
            self.add_card(result_card(
                result.message, result.state, result.seconds
            ))

        for orb in (self.orb, self.mini_orb):
            orb.flash(result.state)

    def update_status(self, current, waiting):
        for orb in (self.orb, self.mini_orb):
            orb.busy = bool(current)

        self.cancel_button.setVisible(waiting > 0)

        if not current:
            self.status_label.setText("Готов к командам")
            return

        if len(current) > 30:
            current = current[:29] + "…"

        text = f"Выполняю: {current}"
        if waiting:
            text += f" (в очереди: {waiting})"

        self.status_label.setText(text)

    def cancel_queue(self):
        count = self.worker.cancel_pending()
        if count:
            self.add_card(result_card(
                f"Отменено команд: {count}", "warning", 0
            ))

    def show_content(self):
        """Настройки, чат или приветствие."""
        if self.settings_open:
            page = self.settings_panel
        elif self.apps_open:
            page = self.apps_page
        elif self.chat_layout.count() > 1:
            page = self.scroll
        else:
            page = self.hero
        self.stack.setCurrentWidget(page)

    def toggle_settings(self):
        self.settings_open = not self.settings_open
        self.apps_open = False
        self.show_content()

    def toggle_apps(self):
        self.apps_open = not self.apps_open
        self.settings_open = False
        if self.apps_open:
            self.apps_page.refresh()
        self.show_content()

    def launch_app(self, name):
        self.run_command(f"открой {name}")

    def apply_settings(self):
        self.backdrop.set_colors(settings.THEMES[self.prefs["theme"]])
        self.setWindowOpacity(self.prefs["opacity"] / 100)

        flag = Qt.WindowType.WindowStaysOnTopHint
        if bool(self.windowFlags() & flag) != self.prefs["on_top"]:
            visible = self.isVisible()
            self.setWindowFlag(flag, self.prefs["on_top"])
            if visible:  # смена флага прячет окно
                self.show()

    def create_tray(self):
        self.tray = None

        if not QSystemTrayIcon.isSystemTrayAvailable():
            return

        QApplication.instance().setQuitOnLastWindowClosed(False)

        self.tray = QSystemTrayIcon(make_icon(), self)
        menu = QMenu()
        menu.addAction("Открыть", self.restore)
        menu.addAction("Выход", QApplication.instance().quit)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self.tray_clicked)
        self.tray.setToolTip("kazAI")
        self.tray.show()

    def tray_clicked(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.restore()

    def restore(self):
        self.showNormal()
        self.activateWindow()

    def closeEvent(self, event):
        if self.tray and self.prefs["to_tray"]:
            event.ignore()
            self.hide()
        else:
            event.accept()
            QApplication.instance().quit()

    def clear_chat(self):
        while self.chat_layout.count() > 1:
            row = self.chat_layout.takeAt(0).layout()

            while row.count():
                widget = row.takeAt(0).widget()
                if widget:
                    widget.deleteLater()

            row.deleteLater()

        self.show_content()
