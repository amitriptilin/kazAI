"""Жидкое стекло на чистом QPainter: без шейдеров и эффектов размытия."""
import math

from PySide6.QtCore import Qt, QTimer, QPointF, QRectF
from PySide6.QtGui import (QColor, QPainter, QPainterPath, QPen, QPixmap,
                           QLinearGradient, QRadialGradient)
from PySide6.QtWidgets import QFrame, QWidget


def rgba(r, g, b, a):
    return QColor(r, g, b, a)


def rim(rect, strength=1.0):
    """Кромка стекла: яркая сверху слева, с отсветом снизу справа."""
    g = QLinearGradient(rect.topLeft(), rect.bottomRight())
    for pos, alpha in ((0, 170), (0.25, 40), (0.7, 18), (1, 105)):
        g.setColorAt(pos, rgba(225, 242, 255, int(alpha * strength)))
    return QPen(g, 1.2)


STATE_COLORS = {
    "idle": ((43, 224, 214), (139, 112, 255), (255, 128, 190)),
    "success": ((60, 232, 140), (43, 224, 214), (170, 255, 120)),
    "warning": ((255, 196, 87), (255, 150, 80), (255, 224, 130)),
    "error": ((255, 75, 100), (255, 120, 80), (210, 50, 130)),
}


class GlassPanel(QFrame):
    def __init__(self, radius=24, tint=22, accent=None):
        super().__init__()
        self.radius, self.tint, self.accent = radius, tint, accent

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        radius = min(self.radius, rect.height() / 2)
        fill = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        fill.setColorAt(0, rgba(235, 245, 255, self.tint + 16))
        fill.setColorAt(0.5, rgba(235, 245, 255, self.tint))
        fill.setColorAt(1, rgba(235, 245, 255, self.tint + 6))
        p.setBrush(fill)
        p.setPen(rim(rect))
        p.drawRoundedRect(rect, radius, radius)
        if self.accent:
            color = STATE_COLORS[self.accent][0]
            p.setBrush(rgba(*color, 34))
            p.setPen(QPen(rgba(*color, 190), 1.4))
            p.drawRoundedRect(rect, radius, radius)


class Backdrop(QWidget):
    """Цветные пятна под стеклом. Рисуются один раз на размер окна."""
    BLOBS = ((0.08, 0.12, 0.62, (43, 196, 201)), (0.95, 0.22, 0.58, (123, 108, 255)),
             (0.72, 1.02, 0.55, (255, 122, 182)), (0.10, 0.95, 0.45, (52, 120, 255)))

    def __init__(self):
        super().__init__()
        self.cache = QPixmap()

    def set_colors(self, colors):
        self.BLOBS = tuple((*blob[:3], color)
                           for blob, color in zip(Backdrop.BLOBS, colors))
        self.cache = QPixmap()
        self.update()

    def paintEvent(self, event):
        if self.cache.size() != self.size():
            self.cache = QPixmap(self.size())
            self.cache.fill(Qt.GlobalColor.transparent)
            p = QPainter(self.cache)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            rect = QRectF(self.rect()).adjusted(1, 1, -1, -1)
            shape = QPainterPath()
            shape.addRoundedRect(rect, 34, 34)
            p.fillPath(shape, QColor(10, 21, 48))
            for x, y, r, color in self.BLOBS:
                center = QPointF(x * self.width(), y * self.height())
                g = QRadialGradient(center, r * self.width())
                g.setColorAt(0, rgba(*color, 135))
                g.setColorAt(0.55, rgba(*color, 45))
                g.setColorAt(1, rgba(*color, 0))
                p.fillPath(shape, g)
            p.strokePath(shape, rim(rect, 0.8))
            p.end()
        QPainter(self).drawPixmap(0, 0, self.cache)


class Droplet(QWidget):
    """Живая капля: контур медленно колышется, внутри переливается цвет."""

    def __init__(self, height=230):
        super().__init__()
        self.phase = 0.0
        self.busy = False
        self.result = None
        self.setFixedHeight(height)
        self.reset = QTimer(self)
        self.reset.setSingleShot(True)
        self.reset.timeout.connect(self.clear_result)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.animate)

    def flash(self, result):
        """Показывает итог команды и возвращается к обычному виду."""
        self.result = result
        self.reset.start(1600)
        self.update()

    def clear_result(self):
        self.result = None
        self.update()

    def showEvent(self, event):
        self.timer.start(33)

    def hideEvent(self, event):
        self.timer.stop()

    def animate(self):
        self.phase += 0.11 if self.busy and not self.result else 0.028
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        t = self.phase
        side = min(self.width(), self.height())
        c, base = QPointF(self.width() / 2, self.height() / 2), side * 0.36

        points = []
        for i in range(72):
            a = i * math.tau / 72
            r = base * (1 + 0.028 * math.sin(3 * a + t * 1.7)
                        + 0.015 * math.sin(5 * a - t * 1.1))
            points.append(c + QPointF(math.cos(a) * r, math.sin(a) * r))
        shape = QPainterPath(points[0])
        for point in points[1:]:
            shape.lineTo(point)
        shape.closeSubpath()

        colors = STATE_COLORS[self.result or "idle"]
        if self.result == "error":
            shake = math.sin(self.reset.remainingTime() / 25) * side * 0.025
            p.translate(shake, 0)

        halo = QRadialGradient(c, side * 0.5)
        halo.setColorAt(0.55, rgba(*colors[0], 80))
        halo.setColorAt(1, rgba(*colors[0], 0))
        p.fillRect(self.rect(), halo)

        p.fillPath(shape, rgba(190, 225, 255, 40))
        p.setClipPath(shape)
        for k, color in enumerate(colors):
            a = t * (0.7 + k * 0.23) + k * 2.1
            spot = c + QPointF(math.cos(a), math.sin(a)) * base * 0.55
            g = QRadialGradient(spot, base * 1.15)
            g.setColorAt(0, rgba(*color, 210))
            g.setColorAt(1, rgba(*color, 0))
            p.fillRect(self.rect(), g)
        shine = c + QPointF(-base * 0.36, -base * 0.46)
        g = QRadialGradient(shine, base * 0.55)
        g.setColorAt(0, rgba(255, 255, 255, 215))
        g.setColorAt(1, rgba(255, 255, 255, 0))
        p.fillRect(self.rect(), g)
        p.setClipping(False)
        p.strokePath(shape, rim(shape.boundingRect()))
