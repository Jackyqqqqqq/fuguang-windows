"""截图区域选择 overlay — 全屏半透明遮罩 + 橡皮筋选区"""

from __future__ import annotations

from PyQt5.QtCore import Qt, QRect, QPoint, pyqtSignal
from PyQt5.QtGui import QPainter, QColor, QPen, QBrush, QCursor
from PyQt5.QtWidgets import QWidget, QApplication

from fuguang.modules.screenshot import capture_fullscreen


class ScreenshotOverlay(QWidget):
    """全屏半透明选区 overlay"""

    region_selected = pyqtSignal(int, int, int, int)  # x, y, w, h
    cancelled = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        self._screenshot = None

        # 窗口属性
        self.setWindowFlags(
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground, False)
        self.setCursor(Qt.CrossCursor)

        # 选区状态
        self._start: QPoint | None = None
        self._end: QPoint | None = None
        self._selecting = False
        self._confirmed = False

    def start(self) -> None:
        """捕获全屏并显示 overlay"""
        screen = QApplication.primaryScreen()
        if screen is None:
            return
        self._screenshot = screen.grabWindow(0).toImage()
        geo = screen.geometry()
        self.setGeometry(geo)
        self.showFullScreen()
        self.raise_()

    # ------------------------------------------------------------------ #
    # 鼠标事件
    # ------------------------------------------------------------------ #

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self._start = event.pos()
            self._end = event.pos()
            self._selecting = True

    def mouseMoveEvent(self, event) -> None:
        if self._selecting and self._start:
            self._end = event.pos()
            self.update()

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.LeftButton and self._selecting:
            self._selecting = False
            if self._start and self._end:
                r = self._selection_rect()
                if r.width() > 5 and r.height() > 5:
                    self._confirmed = True
                    self.region_selected.emit(r.x(), r.y(), r.width(), r.height())
                    self.close()
                    return
            # 选区太小，重新选择
            self._start = None
            self._end = None
            self.update()

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key_Escape:
            self.cancelled.emit()
            self.close()
        elif event.key() == Qt.Key_Return and self._start and self._end:
            r = self._selection_rect()
            if r.width() > 2 and r.height() > 2:
                self._confirmed = True
                self.region_selected.emit(r.x(), r.y(), r.width(), r.height())
                self.close()

    # ------------------------------------------------------------------ #
    # 绘制
    # ------------------------------------------------------------------ #

    def _selection_rect(self) -> QRect:
        if not self._start or not self._end:
            return QRect()
        x = min(self._start.x(), self._end.x())
        y = min(self._start.y(), self._end.y())
        w = abs(self._end.x() - self._start.x())
        h = abs(self._end.y() - self._start.y())
        return QRect(x, y, w, h)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        pw = self.width()
        ph = self.height()

        # 绘制半透明暗色背景
        dim = QColor(0, 0, 0, 120)
        painter.fillRect(0, 0, pw, ph, dim)

        # 如果有选区，挖空选区使其明亮
        if self._start and self._end:
            r = self._selection_rect()
            # 暗色遮罩 (使用 clip 的互补方式)
            painter.setCompositionMode(QPainter.CompositionMode_Clear)
            painter.fillRect(r, QColor(0, 0, 0))
            painter.setCompositionMode(QPainter.CompositionMode_SourceOver)

            # 选区边框
            pen = QPen(QColor("#4A90D9"), 2, Qt.SolidLine)
            painter.setPen(pen)
            painter.drawRect(r)

            # 尺寸标签
            painter.setPen(QColor("#FFFFFF"))
            label = f"{r.width()} x {r.height()}"
            label_x = r.x() + r.width() + 4
            label_y = r.y() + r.height() + 4
            if label_x + 100 > pw:
                label_x = r.x() - 100
            if label_y + 20 > ph:
                label_y = r.y() - 20
            painter.drawText(label_x, label_y, label)

        painter.end()
