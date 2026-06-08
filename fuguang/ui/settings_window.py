# -*- coding: utf-8 -*-
from __future__ import annotations
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QTableWidget,
    QTableWidgetItem, QPushButton, QCheckBox, QComboBox, QLabel,
    QFormLayout, QLineEdit, QMessageBox, QDialog, QHeaderView,
    QGroupBox, QGridLayout,
)
from fuguang.config import ConfigManager
from fuguang.engine.dispatcher import Dispatcher
from fuguang.models.binding import KeyBinding, ActionType, ACTION_LABELS, PARAMLESS_ACTIONS
from fuguang.utils import win_api

class SettingsWindow(QWidget):
    destroyed = pyqtSignal()

    def __init__(self, config, dispatcher, parent=None):
        super().__init__(parent)
        self._config = config
        self._dispatcher = dispatcher
        self.setWindowTitle("浮光设置")
        self.resize(720, 520)
        self.setStyleSheet("QWidget { background: #1a1a1e; }")

        tabs = QTabWidget()
        tabs.addTab(self._create_bindings_tab(), "按键绑定")
        tabs.addTab(self._create_general_tab(), "通用")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(tabs)

    def _create_bindings_tab(self):
        tab = QWidget()
        l = QVBoxLayout(tab)
        l.setContentsMargins(16, 12, 16, 12)
        l.setSpacing(8)

        bar = QHBoxLayout()
        btn_add = QPushButton("+ 添加绑定")
        btn_add.setStyleSheet("QPushButton { background: #5B9BD5; color: #fff; border: none; border-radius: 6px; padding: 6px 18px; font-weight: bold; } QPushButton:hover { background: #3A7CC3; }")
        btn_add.clicked.connect(self._on_add_binding)
        bar.addWidget(btn_add)
        btn_del = QPushButton("删除选中")
        btn_del.setStyleSheet("QPushButton { background: transparent; color: #e55; border: 1px solid #e55; border-radius: 6px; padding: 6px 14px; } QPushButton:hover { background: rgba(238,85,85,0.1); }")
        btn_del.clicked.connect(self._on_remove_binding)
        bar.addWidget(btn_del)
        bar.addStretch()
        l.addLayout(bar)

        self._table = QTableWidget(0, 4)
        self._table.setHorizontalHeaderLabels(["快捷键", "动作", "目标", "启用"])
        self._table.horizontalHeader().setStretchLastSection(True)
        self._table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self._table.setSelectionBehavior(QTableWidget.SelectRows)
        self._table.setAlternatingRowColors(True)
        l.addWidget(self._table)
        self._refresh_table()
        return tab

    def _refresh_table(self):
        self._table.setRowCount(0)
        self._table.setRowCount(len(self._config.bindings))
        for row, b in enumerate(self._config.bindings):
            self._table.setItem(row, 0, QTableWidgetItem(b.key_combo))
            cb = QComboBox()
            for at in ActionType:
                cb.addItem(ACTION_LABELS.get(at, at.value), at.value)
            idx = cb.findData(b.action.value)
            if idx >= 0: cb.setCurrentIndex(idx)
            self._table.setCellWidget(row, 1, cb)
            it = QTableWidgetItem(b.target)
            it.setData(Qt.UserRole, b.id)
            self._table.setItem(row, 2, it)
            ck = QCheckBox()
            ck.setChecked(b.enabled)
            ck.toggled.connect(lambda on, bid=b.id: self._toggle_binding(bid, on))
            self._table.setCellWidget(row, 3, ck)

    def _toggle_binding(self, bid, enabled):
        self._config.update_binding(bid, enabled=enabled)
        self._dispatcher.reload_all()

    def _on_add_binding(self):
        dlg = BindingEditDialog(self._config, self)
        if dlg.exec_() == QDialog.Accepted:
            self._refresh_table()
            self._dispatcher.reload_all()

    def _on_remove_binding(self):
        rows = set(i.row() for i in self._table.selectedItems())
        for row in sorted(rows, reverse=True):
            item = self._table.item(row, 2)
            if item:
                self._config.remove_binding(item.data(Qt.UserRole))
                self._dispatcher.reload_all()
        self._refresh_table()

    def _create_general_tab(self):
        tab = QWidget()
        l = QVBoxLayout(tab)
        l.setContentsMargins(20, 16, 20, 16)
        l.setSpacing(16)

        grp1 = QGroupBox("外观")
        fl1 = QFormLayout()
        cb_theme = QComboBox()
        cb_theme.addItems(["深色", "浅色"])
        cb_theme.setCurrentIndex(0 if self._config.settings.theme == "dark" else 1)
        cb_theme.currentIndexChanged.connect(lambda i: self._config.update_settings(theme="dark" if i == 0 else "light"))
        fl1.addRow("主题:", cb_theme)
        grp1.setLayout(fl1)
        l.addWidget(grp1)

        grp2 = QGroupBox("系统")
        fl2 = QFormLayout()
        cb_auto = QCheckBox("开机自动启动")
        cb_auto.setChecked(self._config.settings.autostart)
        cb_auto.toggled.connect(lambda on: [self._config.update_settings(autostart=on), win_api.set_autostart(on)])
        fl2.addRow(cb_auto)
        le_panel = QLineEdit(self._config.settings.panel_hotkey)
        le_panel.textChanged.connect(lambda t: self._config.update_settings(panel_hotkey=t.strip()))
        fl2.addRow("控制面板快捷键:", le_panel)
        grp2.setLayout(fl2)
        l.addWidget(grp2)

        grp3 = QGroupBox("功能模块")
        gl = QGridLayout()
        mods = [("launcher", "快速启动器"), ("screenshot", "截图标注"), ("clipboard", "剪贴板"), ("image_batch", "图片批处理"), ("wallpaper", "壁纸模糊")]
        for i, (attr, label) in enumerate(mods):
            cb = QCheckBox(label)
            cb.setChecked(getattr(self._config.settings.modules, attr))
            cb.toggled.connect(lambda on, a=attr: self._config.update_settings(modules={a: on}))
            gl.addWidget(cb, i // 2, i % 2)
        grp3.setLayout(gl)
        l.addWidget(grp3)

        l.addStretch()
        return tab

class BindingEditDialog(QDialog):
    def __init__(self, config, parent=None):
        super().__init__(parent)
        self._config = config
        self.setWindowTitle("添加按键绑定")
        self.resize(400, 240)
        self.setStyleSheet("QDialog { background: #1e1e22; }")
        layout = QFormLayout(self)
        layout.setSpacing(10)
        self._le_key = QLineEdit()
        self._le_key.setPlaceholderText("例如: ctrl+shift+w")
        layout.addRow("快捷键:", self._le_key)
        self._cb_action = QComboBox()
        for at in ActionType:
            self._cb_action.addItem(ACTION_LABELS.get(at, at.value), at.value)
        self._cb_action.currentIndexChanged.connect(self._on_action_changed)
        layout.addRow("动作:", self._cb_action)
        self._le_target = QLineEdit()
        self._le_target.setPlaceholderText("路径或URL")
        layout.addRow("目标:", self._le_target)
        self._le_desc = QLineEdit()
        self._le_desc.setPlaceholderText("可选描述")
        layout.addRow("描述:", self._le_desc)
        btn_box = QHBoxLayout()
        btn_save = QPushButton("保存")
        btn_save.setStyleSheet("QPushButton { background: #5B9BD5; color: #fff; border: none; border-radius: 6px; padding: 6px 24px; font-weight: bold; } QPushButton:hover { background: #3A7CC3; }")
        btn_save.clicked.connect(self._on_save)
        btn_cancel = QPushButton("取消")
        btn_cancel.clicked.connect(self.reject)
        btn_box.addWidget(btn_save)
        btn_box.addWidget(btn_cancel)
        layout.addRow("", btn_box)
        self._on_action_changed(0)

    def _on_action_changed(self, idx):
        action_val = self._cb_action.itemData(idx)
        paramless = [a.value for a in PARAMLESS_ACTIONS]
        if action_val in paramless:
            self._le_target.setEnabled(False)
            self._le_target.setText("")
            self._le_target.setPlaceholderText("(无需参数)")
        else:
            self._le_target.setEnabled(True)
            self._le_target.setPlaceholderText("路径或URL")

    def _on_save(self):
        key = self._le_key.text().strip()
        action = self._cb_action.currentData()
        target = self._le_target.text().strip()
        desc = self._le_desc.text().strip()
        if not key:
            QMessageBox.warning(self, "提示", "请输入快捷键")
            return
        if not action:
            QMessageBox.warning(self, "提示", "请选择动作")
            return
        binding = KeyBinding(key_combo=key, action=ActionType(action), target=target, description=desc)
        self._config.add_binding(binding)
        self.accept()
