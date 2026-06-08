"""标注工具栏 — 序号、高亮、箭头、矩形、椭圆、文字、颜色管理"""

from __future__ import annotations

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QColor, QPalette
from PyQt5.QtWidgets import (
    QWidget, QHBoxLayout, QPushButton, QButtonGroup,
    QToolButton, QMenu,
)

from fuguang.modules.screenshot import AnnotationType


# 预设色板
COLOR_PALETTE = [
    "#FF0000",  # 红
    "#FF6600",  # 橙
    "#FFD700",  # 金
    "#00AA00",  # 绿
    "#0066FF",  # 蓝
    "#6600CC",  # 紫
    "#FF00FF",  # 品红
    "#000000",  # 黑
    "#FFFFFF",  # 白
]


class AnnotationBar(QWidget):
    """标注工具条"""

    tool_changed = pyqtSignal(str)      # AnnotationType value
    color_changed = pyqtSignal(str)     # hex color
    undo_requested = pyqtSignal()
    redo_requested = pyqtSignal()
    export_requested = pyqtSignal()
    copy_requested = pyqtSignal()
    close_requested = pyqtSignal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setAutoFillBackground(True)

        pal = self.palette()
        pal.setColor(QPalette.ColorRole.Window, QColor(45, 45, 48))
        self.setPalette(pal)

        self.setFixedHeight(42)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 4, 8, 4)
        layout.setSpacing(4)

        # 工具组
        tools = [
            ("序号", AnnotationType.NUMBER),
            ("高亮", AnnotationType.HIGHLIGHT),
            ("箭头", AnnotationType.ARROW),
            ("矩形", AnnotationType.RECT),
            ("椭圆", AnnotationType.ELLIPSE),
            ("文字", AnnotationType.TEXT),
        ]

        self._tool_group = QButtonGroup(self)
        for label, atype in tools:
            btn = QPushButton(label)
            btn.setCheckable(True)
            btn.setFixedSize(40, 28)
            btn.setStyleSheet("""
                QPushButton { background: #3c3c3c; color: #ccc; border: 1px solid #555; border-radius: 4px; }
                QPushButton:checked { background: #4A90D9; color: #fff; border-color: #4A90D9; }
                QPushButton:hover { background: #505050; }
            """)
            self._tool_group.addButton(btn)
            btn.clicked.connect(lambda checked, a=atype.value: self.tool_changed.emit(a))
            layout.addWidget(btn)

        self._tool_group.buttons()[0].setChecked(True)

        layout.addSpacing(12)

        # 颜色按钮
        self._color_btn = QPushButton("  ■ ")
        self._color_btn.setFixedSize(36, 28)
        self._color_btn.setStyleSheet("background: #3c3c3c; border: 1px solid #555; border-radius: 4px; color: #FF0000;")
        self._color_btn.clicked.connect(self._show_color_menu)
        layout.addWidget(self._color_btn)

        layout.addSpacing(12)

        # 撤销/重做
        btn_undo = QPushButton("↩")
        btn_undo.setFixedSize(32, 28)
        btn_undo.clicked.connect(self.undo_requested.emit)
        layout.addWidget(btn_undo)

        btn_redo = QPushButton("↪")
        btn_redo.setFixedSize(32, 28)
        btn_redo.clicked.connect(self.redo_requested.emit)
        layout.addWidget(btn_redo)

        layout.addStretch()

        # 导出操作
        for label, signal in [
            ("复制", self.copy_requested),
            ("保存", self.export_requested),
        ]:
            btn = QPushButton(label)
            btn.setFixedHeight(28)
            btn.clicked.connect(signal.emit)
            layout.addWidget(btn)

        btn_close = QPushButton("✕")
        btn_close.setFixedSize(32, 28)
        btn_close.clicked.connect(self.close_requested.emit)
        layout.addWidget(btn_close)

    def _show_color_menu(self) -> None:
        menu = QMenu(self)
        for color in COLOR_PALETTE:
            action = menu.addAction(f"  ■  {color}")
            action.setData(color)
        menu.triggered.connect(self._on_color_picked)
        menu.popup(self._color_btn.mapToGlobal(
            self._color_btn.rect().bottomLeft()
        ))

    def _on_color_picked(self, action) -> None:
        color = action.data()
        self._color_btn.setStyleSheet(
            f"background: #3c3c3c; border: 1px solid #555; border-radius: 4px; color: {color};"
        )
        self.color_changed.emit(color)
