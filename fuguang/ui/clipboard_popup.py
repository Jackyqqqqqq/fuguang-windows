# -*- coding: utf-8 -*-
from __future__ import annotations
import time
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPalette, QColor
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QListWidget,
    QListWidgetItem, QPushButton, QApplication, QLabel,
)

class ClipboardPopup(QWidget):
    def __init__(self, store, parent=None):
        super().__init__(parent)
        self._store = store
        self.setWindowTitle("浮光剪贴")
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.resize(420, 480)
        pal = self.palette()
        pal.setColor(QPalette.Window, QColor("#1e1e22"))
        self.setPalette(pal)
        self.setAutoFillBackground(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        hdr = QLabel("浮光剪贴")
        hdr.setStyleSheet("color: #5B9BD5; font-size: 14px; font-weight: bold;")
        layout.addWidget(hdr)

        self._search = QLineEdit()
        self._search.setPlaceholderText("搜索历史记录...")
        self._search.setStyleSheet("QLineEdit { background: #212125; color: #e0e0e0; border: 1px solid #383842; border-radius: 6px; padding: 8px 12px; } QLineEdit:focus { border-color: #5B9BD5; }")
        self._search.textChanged.connect(self._on_search)
        layout.addWidget(self._search)

        self._list = QListWidget()
        self._list.setStyleSheet("QListWidget { background: transparent; border: none; } QListWidget::item { border-bottom: 1px solid #2a2a30; padding: 8px 4px; }")
        self._list.itemActivated.connect(self._on_activate)
        layout.addWidget(self._list)

        bar = QHBoxLayout()
        bar.addStretch()
        btn_close = QPushButton("关闭")
        btn_close.setStyleSheet("QPushButton { background: transparent; color: #a0a0a8; border: 1px solid #383842; border-radius: 4px; padding: 4px 16px; } QPushButton:hover { color: #e0e0e0; border-color: #5B9BD5; }")
        btn_close.clicked.connect(self.hide)
        bar.addWidget(btn_close)
        layout.addLayout(bar)

    def show_and_focus(self):
        self._refresh()
        screen = QApplication.primaryScreen()
        if screen:
            sg = screen.availableGeometry()
            x = (sg.width() - self.width()) // 2
            y = (sg.height() - self.height()) // 2
            self.move(sg.x() + x, sg.y() + y)
        self.show()
        self.raise_()
        self.activateWindow()
        self._search.setFocus()

    def _refresh(self):
        self._list.clear()
        for entry in self._store.get_history(limit=100):
            content_type = entry["content_type"]
            summary = entry.get("summary", "")[:80]
            ts = entry.get("created_at", "")
            if ts:
                try:
                    ts = time.strftime("%H:%M", time.localtime(float(ts)))
                except:
                    ts = ""
            label = f"[{ts}] {summary}" if ts else summary
            item = QListWidgetItem(label)
            item.setData(Qt.UserRole, entry["id"])
            self._list.addItem(item)

    def _on_search(self, text):
        t = text.lower()
        for i in range(self._list.count()):
            item = self._list.item(i)
            if item:
                item.setHidden(t not in item.text().lower())

    def _on_activate(self, item):
        entry_id = item.data(Qt.UserRole)
        if entry_id is not None:
            entry = self._store.get_entry(entry_id)
            if entry and entry.get("text_content"):
                from PyQt5.QtWidgets import QApplication as QA
                QA.clipboard().setText(entry["text_content"])
        self.hide()

    def focusOutEvent(self, event):
        super().focusOutEvent(event)
        self.hide()
