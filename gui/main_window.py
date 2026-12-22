from PySide6.QtCore import Qt, QTimer, QPoint
from PySide6.QtGui import (
    QColor,
    QPainter,
    QRadialGradient,
    QLinearGradient,
    QPen,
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
    QGraphicsDropShadowEffect,
)

from gui.styles import APP_STYLE


class AIOrb(QWidget):
    """Анимированная стеклянная сфера kazAI."""

    def __init__(self):
        super().__init__()

        self.phase = 0.0
        self.setMinimumSize(190, 190)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.animate)
        self.timer.start(30)

    def animate(self):
        self.phase += 0.025
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        side = min(self.width(), self.height()) * 0.72
        x = (self.width() - side) / 2
        y = (self.height() - side) / 2

        pulse = 1.0 + 0.025 * __import__("math").sin(self.phase)

        side *= pulse
        x = (self.width() - side) / 2
        y = (self.height() - side) / 2

        center = QPoint(
            int(x + side * 0.43),
            int(y + side * 0.38),
        )

        # Внешнее голубое свечение
        glow = QRadialGradient(center, side * 0.8)
        glow.setColorAt(0.0, QColor(67, 133, 255, 65))
        glow.setColorAt(0.5, QColor(65, 103, 220, 25))
        glow.setColorAt(1.0, QColor(65, 103, 220, 0))

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(glow)
        painter.drawEllipse(
            int(x - side * 0.15),
            int(y - side * 0.15),
            int(side * 1.3),
            int(side * 1.3),
        )

        # Основная стеклянная сфера
        gradient = QRadialGradient(
            QPoint(int(x + side * 0.34), int(y + side * 0.28)),
            side * 0.95,
        )

        gradient.setColorAt(0.0, QColor(207, 231, 255, 245))
        gradient.setColorAt(0.18, QColor(117, 174, 255, 230))
        gradient.setColorAt(0.48, QColor(78, 111, 226, 220))
        gradient.setColorAt(0.78, QColor(72, 67, 166, 230))
        gradient.setColorAt(1.0, QColor(30, 35, 83, 245))

        painter.setBrush(gradient)
        painter.setPen(
            QPen(QColor(210, 230, 255, 100), 1.2)
        )

        painter.drawEllipse(
            int(x),
            int(y),
            int(side),
            int(side),
        )

        # Световой блик
        highlight = QRadialGradient(
            QPoint(int(x + side * 0.31), int(y + side * 0.22)),
            side * 0.32,
        )
        highlight.setColorAt(0.0, QColor(255, 255, 255, 155))
        highlight.setColorAt(0.45, QColor(220, 240, 255, 45))
        highlight.setColorAt(1.0, QColor(255, 255, 255, 0))

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(highlight)
        painter.drawEllipse(
            int(x + side * 0.08),
            int(y + side * 0.07),
            int(side * 0.5),
            int(side * 0.38),
        )

        painter.end()


class TitleBar(QFrame):
    def __init__(self, parent):
        super().__init__(parent)
        self.parent_window = parent
        self.drag_position = None

        self.setFixedHeight(52)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(15, 5, 10, 5)

        title = QLabel("kazAI")
        title.setStyleSheet(
            "font-size: 15px; font-weight: 700; color: #EAF0FF;"
        )

        subtitle = QLabel("  /  LIQUID GLASS")
        subtitle.setStyleSheet(
            "font-size: 9px; color: #71809E; letter-spacing: 2px;"
        )

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addStretch()

        minimize = QPushButton("—")
        minimize.setObjectName("windowButton")
        minimize.setFixedSize(34, 30)
        minimize.clicked.connect(parent.showMinimized)

        close = QPushButton("×")
        close.setObjectName("closeButton")
        close.setFixedSize(34, 30)
        close.clicked.connect(parent.close)

        layout.addWidget(minimize)
        layout.addWidget(close)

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
        self.setMinimumSize(850, 620)
        self.resize(1100, 760)

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Window
        )
        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground
        )

        self.setStyleSheet(APP_STYLE)

        self.create_interface()

    def create_interface(self):
        outer = QWidget()
        outer_layout = QVBoxLayout(outer)
        outer_layout.setContentsMargins(12, 12, 12, 12)

        self.glass = QFrame()
        self.glass.setObjectName("glassWindow")

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(45)
        shadow.setOffset(0, 12)
        shadow.setColor(QColor(0, 0, 0, 150))
        self.glass.setGraphicsEffect(shadow)

        outer_layout.addWidget(self.glass)
        self.setCentralWidget(outer)

        main_layout = QVBoxLayout(self.glass)
        main_layout.setContentsMargins(12, 8, 12, 12)
        main_layout.setSpacing(8)

        main_layout.addWidget(TitleBar(self))

        content = QHBoxLayout()
        content.setSpacing(12)

        content.addWidget(self.create_sidebar())

        self.content_area = self.create_main_content()
        content.addWidget(self.content_area, 1)

        main_layout.addLayout(content, 1)

    def create_sidebar(self):
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(205)

        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(13, 20, 13, 15)
        layout.setSpacing(9)

        logo = QLabel("kazAI")
        logo.setObjectName("logo")

        subtitle = QLabel("YOUR LOCAL AI ASSISTANT")
        subtitle.setObjectName("subtitle")

        layout.addWidget(logo)
        layout.addWidget(subtitle)
        layout.addSpacing(25)

        new_chat = QPushButton("＋   Новая беседа")
        new_chat.setObjectName("activeNav")
        new_chat.clicked.connect(self.clear_chat)

        history = QPushButton("◷   История")
        settings = QPushButton("⚙   Настройки")
        system = QPushButton("▦   Система")

        layout.addWidget(new_chat)
        layout.addWidget(history)
        layout.addWidget(settings)
        layout.addWidget(system)

        layout.addStretch()

        status = QLabel("●  kazAI работает")
        status.setStyleSheet(
            "color: #82DDB7; font-size: 12px; padding: 8px;"
        )

        version = QLabel("LOCAL ASSISTANT  ·  0.1")
        version.setObjectName("subtitle")

        layout.addWidget(status)
        layout.addWidget(version)

        return sidebar

    def create_main_content(self):
        area = QWidget()
        layout = QVBoxLayout(area)
        layout.setContentsMargins(12, 8, 12, 10)
        layout.setSpacing(12)

        header = QHBoxLayout()

        title = QLabel("Ваш личный ассистент")
        title.setObjectName("sectionTitle")

        online = QLabel("●  ONLINE")
        online.setStyleSheet(
            "color: #82DDB7; font-size: 10px; letter-spacing: 2px;"
        )

        header.addWidget(title)
        header.addStretch()
        header.addWidget(online)

        layout.addLayout(header)

        self.orb = AIOrb()
        layout.addWidget(self.orb, 0, Qt.AlignmentFlag.AlignCenter)

        greeting = QLabel("Привет! Я kazAI.")
        greeting.setStyleSheet(
            "font-size: 24px; font-weight: 600; color: #F1F4FF;"
        )
        greeting.setAlignment(Qt.AlignmentFlag.AlignCenter)

        description = QLabel(
            "Твой персональный помощник для управления компьютером."
        )
        description.setObjectName("muted")
        description.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout.addWidget(greeting)
        layout.addWidget(description)

        layout.addSpacing(8)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground
        )
        self.scroll.viewport().setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground
        )
        self.scroll.viewport().setStyleSheet(
            "background: transparent; border: none;"
        )
        self.scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        self.chat_container = QWidget()
        self.chat_container.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground
        )
        self.chat_container.setStyleSheet(
            "background: transparent;"
        )
        self.chat_layout = QVBoxLayout(self.chat_container)
        self.chat_layout.setContentsMargins(8, 8, 8, 8)
        self.chat_layout.setSpacing(10)
        self.chat_layout.addStretch()

        self.scroll.setWidget(self.chat_container)
        layout.addWidget(self.scroll, 1)

        input_frame = QFrame()
        input_frame.setObjectName("inputContainer")

        input_layout = QHBoxLayout(input_frame)
        input_layout.setContentsMargins(9, 3, 5, 3)
        input_layout.setSpacing(7)

        self.message_input = QLineEdit()
        self.message_input.setPlaceholderText(
            "Напиши, что мне сделать..."
        )
        self.message_input.returnPressed.connect(self.send_message)

        send_button = QPushButton("Отправить")
        send_button.setObjectName("sendButton")
        send_button.clicked.connect(self.send_message)

        input_layout.addWidget(self.message_input, 1)
        input_layout.addWidget(send_button)

        layout.addWidget(input_frame)

        footer = QLabel(
            "kazAI работает локально на твоём компьютере"
        )
        footer.setObjectName("subtitle")
        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout.addWidget(footer)

        return area

    def add_message(self, message, is_user):
        bubble = QFrame()
        bubble.setObjectName(
            "userBubble" if is_user else "assistantBubble"
        )
        bubble.setMaximumWidth(520)
        bubble.setSizePolicy(
            QSizePolicy.Policy.Maximum,
            QSizePolicy.Policy.Minimum,
        )

        bubble_layout = QVBoxLayout(bubble)
        bubble_layout.setContentsMargins(15, 10, 15, 10)

        label = QLabel(message)
        label.setWordWrap(True)
        label.setStyleSheet("""
            font-family: "Nunito Sans";
            font-size: 14px;
            font-weight: 600;
            color: #EDF1FC;
        """)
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

        self.add_message(message, True)
        self.message_input.clear()

        self.add_message(
            "Интерфейс готов! Подключение ядра kazAI будет "
            "следующим этапом.",
            False,
        )

    def clear_chat(self):
        while self.chat_layout.count() > 1:
            item = self.chat_layout.takeAt(0)

            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                while item.layout().count():
                    child = item.layout().takeAt(0)
                    if child.widget():
                        child.widget().deleteLater()
