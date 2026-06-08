"""系统托盘图标与右键菜单"""

from __future__ import annotations

from PyQt5.QtCore import pyqtSignal, QObject
from PyQt5.QtGui import QIcon, QPixmap, QPainter, QColor, QFont
from PyQt5.QtWidgets import QSystemTrayIcon, QMenu, QApplication, QAction

from fuguang.utils.resources import icon_path


def _create_default_icon(size: int = 64) -> QIcon:
    """生成默认应用图标（一个圆角方形 + '浮' 字）"""
    pixmap = QPixmap(size, size)
    pixmap.fill(QColor(0, 0, 0, 0))  # 透明背景

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)

    # 圆角方形背景
    bg = QColor("#4A90D9")
    painter.setBrush(bg)
    painter.setPen(bg)
    margin = size * 0.1
    painter.drawRoundedRect(
        int(margin), int(margin),
        int(size - 2 * margin), int(size - 2 * margin),
        size * 0.22, size * 0.22,
    )

    # 文字 "浮"
    painter.setPen(QColor("#FFFFFF"))
    font = QFont("Microsoft YaHei", int(size * 0.45), QFont.Bold)
    painter.setFont(font)
    painter.drawText(pixmap.rect(), 0x0084, "浮")  # 0x0084 = Qt.AlignCenter

    painter.end()
    return QIcon(pixmap)


class TrayManager(QObject):
    """管理系统托盘图标和菜单"""

    # 信号
    show_panel_requested = pyqtSignal()
    show_settings_requested = pyqtSignal()
    quit_requested = pyqtSignal()

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._tray = QSystemTrayIcon(parent=None)
        self._tray.setToolTip("浮光软件")

        # 图标：优先使用资源文件，否则动态生成
        icon_file = icon_path("app.png")
        import os as _os
        if _os.path.exists(icon_file):
            self._tray.setIcon(QIcon(icon_file))
        else:
            self._tray.setIcon(_create_default_icon())

        # 右键菜单
        menu = QMenu()
        act_panel = QAction("控制面板", menu)
        act_panel.triggered.connect(self.show_panel_requested.emit)
        menu.addAction(act_panel)

        act_settings = QAction("设置", menu)
        act_settings.triggered.connect(self.show_settings_requested.emit)
        menu.addAction(act_settings)

        menu.addSeparator()

        act_quit = QAction("退出", menu)
        act_quit.triggered.connect(self.quit_requested.emit)
        menu.addAction(act_quit)

        self._tray.setContextMenu(menu)

        # 左键单击显示/隐藏控制面板
        self._tray.activated.connect(self._on_activated)

    def show(self) -> None:
        self._tray.show()

    def hide(self) -> None:
        self._tray.hide()

    def show_message(self, title: str, message: str, icon=QSystemTrayIcon.Information, duration: int = 3000) -> None:
        self._tray.showMessage(title, message, icon, duration)

    def _on_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason == QSystemTrayIcon.Trigger:  # 左键单击
            self.show_panel_requested.emit()
        elif reason == QSystemTrayIcon.DoubleClick:
            self.show_panel_requested.emit()
