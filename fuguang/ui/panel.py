# -*- coding: utf-8 -*-
from __future__ import annotations
from PyQt5.QtCore import Qt, QPropertyAnimation, QEasingCurve, QRect, pyqtProperty
from PyQt5.QtGui import QColor, QPalette
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QLineEdit, QLabel, QGraphicsDropShadowEffect,
    QGridLayout, QPushButton, QScrollArea, QFrame, QApplication,
)
from fuguang.config import ConfigManager
from fuguang.engine.dispatcher import Dispatcher
from fuguang.models.binding import PRESET_KEYS, ACTION_LABELS

PRESET_KEYS_UPPER = [k.upper() for k in PRESET_KEYS]
KEYS_PER_ROW = 10

class KeyButton(QPushButton):
    def __init__(self, key, parent=None):
        super().__init__(key, parent)
        self._key = key
        self.setFixedSize(52, 52)
        self.setCursor(Qt.PointingHandCursor)
        self._unbound_ss = "QPushButton { background: #28282e; color: #a0a0a8; border: 1px solid #383842; border-radius: 8px; font-size: 15px; font-weight: bold; } QPushButton:hover { background: #3a4448; border-color: #5B9BD5; color: #e0e0e0; }"
        self._bound_ss = "QPushButton { background: #1e3a5f; color: #5B9BD5; border: 1px solid #5B9BD5; border-radius: 8px; font-size: 15px; font-weight: bold; } QPushButton:hover { background: #2a4a6f; }"
        self.setStyleSheet(self._unbound_ss)

    def set_bound(self, bound, desc=""):
        if bound:
            self.setStyleSheet(self._bound_ss)
            self.setToolTip(desc)
        else:
            self.setStyleSheet(self._unbound_ss)
            self.setToolTip("")

class ControlPanel(QWidget):
    def __init__(self, config, dispatcher, parent=None):
        super().__init__(parent)
        self._config = config
        self._dispatcher = dispatcher
        self.setWindowTitle("浮光")
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setFixedSize(620, 500)
        pal = self.palette()
        pal.setColor(QPalette.Window, QColor("#1e1e22"))
        self.setPalette(pal)
        self.setAutoFillBackground(True)

        main = QVBoxLayout(self)
        main.setContentsMargins(20, 16, 20, 16)
        main.setSpacing(12)

        title = QLabel("浮光")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("color: #5B9BD5; font-size: 16px; font-weight: bold;")
        main.addWidget(title)

        self._search = QLineEdit()
        self._search.setPlaceholderText("搜索按键或功能...")
        self._search.setStyleSheet("QLineEdit { background: #212125; color: #e0e0e0; border: 1px solid #383842; border-radius: 8px; padding: 10px 14px; font-size: 15px; } QLineEdit:focus { border-color: #5B9BD5; }")
        self._search.textChanged.connect(self._on_search)
        main.addWidget(self._search)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")

        grid_w = QWidget()
        grid_w.setStyleSheet("background: transparent;")
        grid = QGridLayout(grid_w)
        grid.setSpacing(6)
        self._key_btns = []
        for idx, k in enumerate(PRESET_KEYS_UPPER):
            btn = KeyButton(k)
            btn.clicked.connect(lambda ch, key=k: self._on_key_clicked(key))
            row, col = divmod(idx, KEYS_PER_ROW)
            grid.addWidget(btn, row, col, Qt.AlignCenter)
            self._key_btns.append(btn)
        scroll.setWidget(grid_w)
        main.addWidget(scroll)
        self._refresh_keys()

    def _refresh_keys(self):
        bindings = {b.key_combo.upper(): b for b in self._config.get_enabled_bindings()}
        for btn in self._key_btns:
            k = btn._key
            if k in bindings:
                b = bindings[k]
                btn.set_bound(True, b.description or ACTION_LABELS.get(b.action, str(b.action)))
            else:
                btn.set_bound(False)

    def _on_key_clicked(self, key):
        binding = self._config.get_binding_by_key(key.lower())
        if binding:
            self._dispatcher.dispatch(binding)
            self.hide()

    def _on_search(self, text):
        t = text.upper()
        if not t:
            for btn in self._key_btns:
                btn.setVisible(True)
            self._refresh_keys()
        else:
            bindings = {b.key_combo.upper(): b for b in self._config.get_enabled_bindings()}
            for btn in self._key_btns:
                k = btn._key
                b = bindings.get(k)
                label = ACTION_LABELS.get(b.action, "").upper() if b and b.action in ACTION_LABELS else ""
                desc = b.description.upper() if b and b.description else ""
                visible = t in k or t in label or t in desc
                btn.setVisible(visible)

    def showEvent(self, event):
        super().showEvent(event)
        screen = QApplication.primaryScreen()
        if screen:
            sg = screen.availableGeometry()
            self.move(sg.x() + (sg.width() - self.width()) // 2, sg.y() + 40)
        self._search.clear()
        self._search.setFocus()
        self._refresh_keys()

    def focusOutEvent(self, event):
        super().focusOutEvent(event)
        self.hide()
