"""批量图片处理窗口 — 拖拽导入、缩略图网格、操作面板"""

from __future__ import annotations

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QPixmap, QImage
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QListWidget, QListWidgetItem, QFileDialog, QFormLayout,
    QSpinBox, QComboBox, QSlider, QGroupBox, QGridLayout,
    QCheckBox, QProgressBar, QMessageBox,
)

from fuguang.modules.image_batch import BatchProcessor, ImageItem, EXPORT_FORMATS


class ImageBatchWindow(QWidget):
    """批量图片处理主窗口"""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._processor = BatchProcessor()

        self.setWindowTitle("浮光批量图片处理")
        self.resize(720, 520)
        self.setAcceptDrops(True)

        main = QHBoxLayout(self)

        # 左侧：图片网格
        left = QVBoxLayout()

        lbl = QLabel("拖拽图片到此处，或点击导入")
        left.addWidget(lbl)

        self._grid = QListWidget()
        self._grid.setViewMode(QListWidget.IconMode)
        self._grid.setIconSize(self._grid.iconSize())
        self._grid.setResizeMode(QListWidget.Adjust)
        self._grid.setDragDropMode(QListWidget.NoDragDrop)
        left.addWidget(self._grid)

        btn_import = QPushButton("导入图片...")
        btn_import.clicked.connect(self._on_import)
        left.addWidget(btn_import)

        main.addLayout(left, 2)

        # 右侧：操作面板
        right = QVBoxLayout()

        # 尺寸调整
        grp_size = QGroupBox("尺寸调整")
        fl = QFormLayout()
        self._sp_w = QSpinBox()
        self._sp_w.setRange(1, 9999)
        self._sp_w.setValue(500)
        fl.addRow("宽度:", self._sp_w)
        self._sp_h = QSpinBox()
        self._sp_h.setRange(1, 9999)
        self._sp_h.setValue(500)
        fl.addRow("高度:", self._sp_h)
        self._cb_ratio = QCheckBox("锁定比例")
        self._cb_ratio.setChecked(True)
        fl.addRow("", self._cb_ratio)
        btn_resize = QPushButton("应用调整")
        btn_resize.clicked.connect(self._on_resize)
        fl.addRow(btn_resize)
        grp_size.setLayout(fl)
        right.addWidget(grp_size)

        # 格式转换
        grp_fmt = QGroupBox("格式转换")
        fl2 = QFormLayout()
        self._cb_fmt = QComboBox()
        self._cb_fmt.addItems(list(EXPORT_FORMATS.keys()))
        fl2.addRow("目标格式:", self._cb_fmt)
        self._sl_quality = QSlider(Qt.Orientation.Horizontal)
        self._sl_quality.setRange(10, 100)
        self._sl_quality.setValue(90)
        fl2.addRow("质量:", self._sl_quality)
        btn_convert = QPushButton("批量转换")
        btn_convert.clicked.connect(self._on_convert)
        fl2.addRow(btn_convert)
        grp_fmt.setLayout(fl2)
        right.addWidget(grp_fmt)

        # 导出
        grp_export = QGroupBox("导出")
        fl3 = QFormLayout()
        btn_export = QPushButton("一键导出到文件夹...")
        btn_export.clicked.connect(self._on_export)
        fl3.addRow(btn_export)
        grp_export.setLayout(fl3)
        right.addWidget(grp_export)

        right.addStretch()

        # 进度
        self._progress = QProgressBar()
        self._progress.setVisible(False)
        right.addWidget(self._progress)

        main.addLayout(right, 1)

    # ------------------------------------------------------------------ #
    # 拖拽支持
    # ------------------------------------------------------------------ #

    def dragEnterEvent(self, event) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event) -> None:
        paths = []
        for url in event.mimeData().urls():
            path = url.toLocalFile()
            if path:
                paths.append(path)
        if paths:
            count = self._processor.add_files(paths)
            self._refresh_grid()
            QMessageBox.information(self, "导入完成", f"成功导入 {count} 张图片")

    # ------------------------------------------------------------------ #
    # 操作
    # ------------------------------------------------------------------ #

    def _on_import(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(
            self, "选择图片",
            "",
            "图片文件 (*.png *.jpg *.jpeg *.bmp *.webp);;所有文件 (*.*)"
        )
        if files:
            count = self._processor.add_files(files)
            self._refresh_grid()
            QMessageBox.information(self, "导入完成", f"成功导入 {count} 张图片")

    def _refresh_grid(self) -> None:
        self._grid.clear()
        for item in self._processor.items:
            thumb = item.load_thumb((80, 80))
            if thumb:
                # PIL → QPixmap
                data = thumb.tobytes("raw", "RGB")
                qimg = QImage(data, thumb.width, thumb.height, thumb.width * 3, QImage.Format_RGB888)
                pix = QPixmap.fromImage(qimg)
                icon = self._grid.iconSize()
                list_item = QListWidgetItem()
                list_item.setIcon(QPixmap(pix))
                list_item.setText(item.filename[:20])
                self._grid.addItem(list_item)

    def _on_resize(self) -> None:
        if not self._processor.items:
            QMessageBox.warning(self, "无图片", "请先导入图片")
            return
        w = self._sp_w.value()
        h = self._sp_h.value()
        keep = self._cb_ratio.isChecked()
        self._progress.setVisible(True)
        self._progress.setRange(0, 0)
        count = self._processor.resize_all(w, h, keep)
        self._progress.setVisible(False)
        QMessageBox.information(self, "完成", f"已调整 {count} 张图片尺寸")

    def _on_convert(self) -> None:
        if not self._processor.items:
            QMessageBox.warning(self, "无图片", "请先导入图片")
            return
        out_dir = QFileDialog.getExistingDirectory(self, "选择输出目录")
        if not out_dir:
            return
        fmt = self._cb_fmt.currentText()
        quality = self._sl_quality.value()
        count = self._processor.convert_all(fmt, out_dir, quality)
        QMessageBox.information(self, "完成", f"已转换 {count} 张图片到 {out_dir}")

    def _on_export(self) -> None:
        if not self._processor.items:
            QMessageBox.warning(self, "无图片", "请先导入图片")
            return
        out_dir = QFileDialog.getExistingDirectory(self, "选择输出目录")
        if not out_dir:
            return
        count = self._processor.export_all(out_dir)
        QMessageBox.information(self, "完成", f"已导出 {count} 张图片到 {out_dir}")
