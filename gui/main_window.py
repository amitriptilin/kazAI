from concurrent.futures import ThreadPoolExecutor

from PySide6.QtCore import Qt, QTimer, QPoint, Signal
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
    QSizeGrip,
    QSystemTrayIcon,
    QMenu,
)

from executor import handle_command
from gui.glass import Backdrop, Droplet, GlassPanel
from gui.styles import APP_STYLE

CHIPS = (
    ("Состояние ПК", "покажи состояние системы"),
    ("Скриншот", "сделай скриншот"),
    ("Без звука", "выключи звук"),
    ("Пауза", "останови музыку"),
)


def init_com():
    """pycaw (громкость) требует инициализации COM в своём потоке."""
    try:
        import comtypes
        comtypes.CoInitialize()
    except (ImportError, OSError):
        pass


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
    reply_ready = Signal(str)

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

        self.create_interface()

        # Один рабочий поток: команды идут по очереди, окно не зависает
        self.worker = ThreadPoolExecutor(max_workers=1, initializer=init_com)
        self.reply_ready.connect(self.show_reply)
        self.create_tray()

    def create_interface(self):
        backdrop = Backdrop()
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
        layout.addWidget(self.hero, 1)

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
        self.scroll.hide()
        layout.addWidget(self.scroll, 1)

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
        self.hero.hide()
        self.scroll.show()

        bubble = GlassPanel(radius=20, tint=52 if is_user else 18)
        bubble.setMaximumWidth(460)
        bubble.setSizePolicy(
            QSizePolicy.Policy.Maximum,
            QSizePolicy.Policy.Minimum,
        )

        bubble_layout = QVBoxLayout(bubble)
        bubble_layout.setContentsMargins(17, 11, 17, 11)

        label = QLabel(message)
        label.setTextFormat(Qt.TextFormat.PlainText)
        label.setWordWrap(True)
        bubble_layout.addWidget(label)

        row = QHBoxLayout()

        if is_user:
            row.addStretch()
            row.addWidget(bubble)
        else:
            row.addWidget(bubble)
            row.addStretch()

        index = self.chat_layout.count() - 1
        self.chat_layout.insertLayout(index, row)

        QTimer.singleShot(
            50,
            lambda: self.scroll.verticalScrollBar().setValue(
                self.scroll.verticalScrollBar().maximum()
            ),
        )

    def send_message(self):
        message = self.message_input.text().strip()

        if not message:
            return

        self.message_input.clear()
        self.run_command(message)

    def run_command(self, message):
        self.add_message(message, True)
        self.orb.busy = True
        self.worker.submit(self.execute, message)

    def execute(self, message):
        """Выполняется в рабочем потоке: виджеты отсюда не трогаем."""
        try:
            result = handle_command(message)
            if result["status"] == "CHAT":
                reply = "Болтать я пока не умею, только выполнять команды."
            else:
                reply = result["message"]
        except Exception as error:
            reply = f"Ошибка: {error}"

        self.reply_ready.emit(reply)

    def show_reply(self, reply):
        self.orb.busy = False
        self.add_message(reply, False)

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
        if self.tray:
            event.ignore()
            self.hide()
        else:
            event.accept()

    def clear_chat(self):
        while self.chat_layout.count() > 1:
            row = self.chat_layout.takeAt(0).layout()

            while row.count():
                widget = row.takeAt(0).widget()
                if widget:
                    widget.deleteLater()

            row.deleteLater()

        self.scroll.hide()
        self.hero.show()
