"""标注编辑器 — 截图背景 + 标注元素的绘制/编辑/导出"""

from __future__ import annotations

import logging
from typing import Optional

from PyQt5.QtCore import Qt, QRectF, QPointF, pyqtSignal
from PyQt5.QtGui import (
    QPainter, QPen, QBrush, QColor, QFont, QImage, QPixmap, QFontMetrics,
)
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QGraphicsView, QGraphicsScene,
    QGraphicsPixmapItem, QGraphicsItem, QInputDialog,
    QGraphicsEllipseItem, QGraphicsRectItem, QGraphicsLineItem,
    QGraphicsTextItem, QGraphicsPathItem,
)

from PIL import Image, ImageGrab

from fuguang.modules.screenshot import Annotation, AnnotationType
from fuguang.ui.widgets.annotation_bar import AnnotationBar, COLOR_PALETTE

logger = logging.getLogger(__name__)


class AnnotationGraphicsItem(QGraphicsItem):
    """封装一个标注元素的可交互图形项"""

    def __init__(self, annotation: Annotation, parent=None):
        super().__init__(parent)
        self.ann = annotation
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, True)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable, True)
        self.setAcceptHoverEvents(True)

    def mouseDoubleClickEvent(self, event) -> None:
        """双击编辑标注文字或序号"""
        if self.ann.type == AnnotationType.NUMBER:
            num, ok = QInputDialog.getInt(
                None, "修改序号", "设置当前编号(后续自动重排):",
                value=int(self.ann.label or "1"), min=1, max=999,
            )
            if ok:
                self.ann.label = str(num)
                self.ann.order = num
                self.update()
                if self.scene():
                    self.scene()._renumber_from(self, num)
        elif self.ann.type == AnnotationType.TEXT:
            text, ok = QInputDialog.getText(
                None, "编辑文本", "输入标注文字:", text=self.ann.label,
            )
            if ok and text:
                self.ann.label = text
                self.update()
        super().mouseDoubleClickEvent(event)

    def boundingRect(self) -> QRectF:
        r = self.ann.rect
        return QRectF(r[0] - 5, r[1] - 5, r[2] + 10, r[3] + 10)

    def paint(self, painter: QPainter, option, widget=None) -> None:
        color = QColor(self.ann.color)
        pen = QPen(color, 2)
        painter.setPen(pen)

        r = self.ann.rect

        if self.ann.type == AnnotationType.NUMBER:
            # 圆圈 + 数字
            cx = r[0] + r[2] / 2
            cy = r[1] + r[3] / 2
            radius = max(r[2], r[3]) / 2
            painter.setBrush(QColor(255, 255, 255))
            painter.drawEllipse(QPointF(cx, cy), radius, radius)
            # 数字
            painter.setFont(QFont("Arial", max(10, int(radius * 0.8)), QFont.Bold))
            painter.drawText(QRectF(r[0], r[1], r[2], r[3]), Qt.AlignmentFlag.AlignCenter, self.ann.label)

        elif self.ann.type == AnnotationType.HIGHLIGHT:
            brush = QColor(color.red(), color.green(), color.blue(), 80)
            painter.fillRect(QRectF(r[0], r[1], r[2], r[3]), brush)

        elif self.ann.type == AnnotationType.ARROW:
            painter.drawLine(self.ann.x1, self.ann.y1, self.ann.x2, self.ann.y2)
            # 简单箭头头部
            painter.drawLine(
                self.ann.x1, self.ann.y1,
                self.ann.x1 + 10, self.ann.y1 - 5,
            )
            painter.drawLine(
                self.ann.x1, self.ann.y1,
                self.ann.x1 + 10, self.ann.y1 + 5,
            )

        elif self.ann.type == AnnotationType.RECT:
            painter.drawRect(QRectF(r[0], r[1], r[2], r[3]))

        elif self.ann.type == AnnotationType.ELLIPSE:
            painter.drawEllipse(QRectF(r[0], r[1], r[2], r[3]))

        elif self.ann.type == AnnotationType.TEXT:
            painter.setFont(QFont("Microsoft YaHei", 14))
            painter.drawText(QRectF(r[0], r[1], r[2], r[3]),
                           Qt.TextFlag.TextWordWrap, self.ann.label)


class AnnotationScene(QGraphicsScene):
    """标注场景"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_tool: AnnotationType = AnnotationType.NUMBER
        self._current_color: str = "#FF0000"
        self._next_number: int = 1
        self._annotations: list[Annotation] = []
        self._items: list[AnnotationGraphicsItem] = []

        self._drawing = False
        self._start_point: QPointF | None = None
        self._preview_item: QGraphicsRectItem | None = None

    # ------------------------------------------------------------------ #
    # 属性
    # ------------------------------------------------------------------ #

    def set_tool(self, tool_type: str) -> None:
        self._current_tool = AnnotationType(tool_type)

    def set_color(self, color: str) -> None:
        self._current_color = color

    def set_all_colors(self, color: str) -> None:
        """统一修改所有标注的颜色"""
        self._current_color = color
        for item in self._items:
            item.ann.color = color
            item.update()

    @property
    def annotations(self) -> list[Annotation]:
        return [item.ann for item in self._items]

    # ------------------------------------------------------------------ #
    # 鼠标交互
    # ------------------------------------------------------------------ #

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self._drawing = True
            self._start_point = event.scenePos()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._drawing and self._start_point:
            if self._preview_item:
                self.removeItem(self._preview_item)
                self._preview_item = None
            p1 = self._start_point
            p2 = event.scenePos()
            r = QRectF(min(p1.x(), p2.x()), min(p1.y(), p2.y()),
                        abs(p2.x() - p1.x()), abs(p2.y() - p1.y()))
            self._preview_item = QGraphicsRectItem(r)
            self._preview_item.setPen(QPen(QColor(self._current_color), 1, Qt.DashLine))
            self.addItem(self._preview_item)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.LeftButton and self._drawing:
            self._drawing = False
            if self._preview_item:
                self.removeItem(self._preview_item)
                self._preview_item = None
            if self._start_point:
                end = event.scenePos()
                self._create_annotation(self._start_point, end)
                self._start_point = None
        super().mouseReleaseEvent(event)

    def _renumber_from(self, target_item: AnnotationGraphicsItem, start_num: int) -> None:
        """从指定 item 开始链式重排后续序号"""
        n = start_num + 1
        found = False
        for item in self._items:
            if item is target_item:
                found = True
                continue
            if found and item.ann.type == AnnotationType.NUMBER:
                item.ann.label = str(n)
                item.ann.order = n
                item.update()
                n += 1
        self._next_number = n

    def _create_annotation(self, p1: QPointF, p2: QPointF) -> None:
        w = p2.x() - p1.x()
        h = p2.y() - p1.y()

        if abs(w) < 5 and abs(h) < 5 and self._current_tool != AnnotationType.TEXT:
            return  # 太小忽略

        label = ""
        if self._current_tool == AnnotationType.NUMBER:
            label = str(self._next_number)
            self._next_number += 1

        ann = Annotation(
            type=self._current_tool,
            x1=int(p1.x()), y1=int(p1.y()),
            x2=int(p2.x()), y2=int(p2.y()),
            label=label,
            color=self._current_color,
            order=len(self._items),
        )

        item = AnnotationGraphicsItem(ann)
        self.addItem(item)
        self._items.append(item)

    def undo(self) -> None:
        if self._items:
            item = self._items.pop()
            self.removeItem(item)
            if item.ann.type == AnnotationType.NUMBER:
                self._renumber()

    def _renumber(self) -> None:
        """重新编号所有序号标注"""
        n = 1
        for item in self._items:
            if item.ann.type == AnnotationType.NUMBER:
                item.ann.label = str(n)
                item.ann.order = n
                item.update()
                n += 1


class AnnotationEditor(QWidget):
    """标注编辑器主窗口"""

    finished = pyqtSignal(Image.Image)  # 返回标注后的 PIL Image
    closed = pyqtSignal()

    def __init__(self, pixmap: QPixmap, parent=None) -> None:
        super().__init__(parent)
        self._pixmap = pixmap

        self.setWindowTitle("浮光截图标注")
        self.setWindowFlags(
            Qt.Window
            | Qt.WindowStaysOnTopHint
        )
        self.resize(pixmap.width() + 20, pixmap.height() + 60)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # 工具栏
        self._bar = AnnotationBar()
        self._bar.tool_changed.connect(self._on_tool_changed)
        self._bar.color_changed.connect(self._on_color_changed)
        self._bar.undo_requested.connect(self._on_undo)
        self._bar.copy_requested.connect(self._on_copy)
        self._bar.export_requested.connect(self._on_export)
        self._bar.close_requested.connect(self._on_close)
        layout.addWidget(self._bar)

        # 画布
        self._view = QGraphicsView()
        self._view.setRenderHint(QPainter.Antialiasing)
        self._view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._view.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._view.setStyleSheet("border: none; background: #2d2d30;")

        self._scene = AnnotationScene()
        self._view.setScene(self._scene)

        # 背景图
        bg = QGraphicsPixmapItem(self._pixmap)
        self._scene.addItem(bg)
        self._scene.setSceneRect(0, 0, self._pixmap.width(), self._pixmap.height())

        layout.addWidget(self._view)

    def _on_tool_changed(self, tool_type: str) -> None:
        self._scene.set_tool(tool_type)

    def _on_color_changed(self, color: str) -> None:
        self._scene.set_all_colors(color)

    def _on_undo(self) -> None:
        self._scene.undo()

    def _on_copy(self) -> None:
        """渲染到剪贴板"""
        img = self._render_to_pil()
        if img:
            from PyQt5.QtWidgets import QApplication
            from PyQt5.QtGui import QImage
            qimg = self._view.grab().toImage()
            QApplication.clipboard().setImage(qimg)
            self.closed.emit()
            self.close()

    def _on_export(self) -> None:
        """保存为文件"""
        img = self._render_to_pil()
        if not img:
            return
        from PyQt5.QtWidgets import QFileDialog
        path, _ = QFileDialog.getSaveFileName(
            self, "保存截图", "", "PNG (*.png);;JPEG (*.jpg)"
        )
        if path:
            img.save(path)
            from fuguang.utils.win_api import start_file
            start_file(path)
        self.closed.emit()
        self.close()

    def _on_close(self) -> None:
        self.closed.emit()
        self.close()

    def _render_to_pil(self) -> Image.Image:
        """将当前场景渲染为 PIL Image"""
        img = self._view.grab().toImage()
        img = img.convertToFormat(QImage.Format.Format_ARGB32)
        ptr = img.bits()
        ptr.setsize(img.sizeInBytes())
        from PIL import Image as PILImage
        return PILImage.frombuffer(
            "RGBA", (img.width(), img.height()),
            ptr, "raw", "BGRA", 0, 1,
        )
