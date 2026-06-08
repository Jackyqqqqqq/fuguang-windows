"""截图模块 — 屏幕捕获 + 标注数据结构"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Optional

from PIL import Image, ImageGrab

logger = logging.getLogger(__name__)


# ------------------------------------------------------------------ #
# 标注数据结构
# ------------------------------------------------------------------ #

class AnnotationType(StrEnum):
    NUMBER = "number"       # 序号标注
    HIGHLIGHT = "highlight" # 高亮笔
    ARROW = "arrow"         # 箭头
    RECT = "rect"           # 矩形框
    ELLIPSE = "ellipse"     # 椭圆框
    TEXT = "text"           # 文字标注


@dataclass
class Annotation:
    """单个标注元素"""
    type: AnnotationType
    x1: int
    y1: int
    x2: int
    y2: int
    label: str = ""            # 序号或文字内容
    color: str = "#FF0000"     # 当前颜色 (hex)
    order: int = 0             # 序号排序
    id: str = ""

    def __post_init__(self) -> None:
        if not self.id:
            import uuid
            self.id = f"ann_{uuid.uuid4().hex[:6]}"

    @property
    def rect(self) -> tuple[int, int, int, int]:
        """返回标准化矩形 (x, y, w, h)"""
        x = min(self.x1, self.x2)
        y = min(self.y1, self.y2)
        w = abs(self.x2 - self.x1)
        h = abs(self.y2 - self.y1)
        return (x, y, w, h)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "type": self.type.value,
            "x1": self.x1, "y1": self.y1,
            "x2": self.x2, "y2": self.y2,
            "label": self.label,
            "color": self.color,
            "order": self.order,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Annotation":
        return cls(
            id=data.get("id", ""),
            type=AnnotationType(data["type"]),
            x1=data["x1"], y1=data["y1"],
            x2=data["x2"], y2=data["y2"],
            label=data.get("label", ""),
            color=data.get("color", "#FF0000"),
            order=data.get("order", 0),
        )


# ------------------------------------------------------------------ #
# 屏幕截图
# ------------------------------------------------------------------ #

def capture_fullscreen() -> Image.Image:
    """全屏截图，返回 PIL Image"""
    return ImageGrab.grab()


def capture_region(x: int, y: int, w: int, h: int) -> Image.Image:
    """区域截图"""
    return ImageGrab.grab(bbox=(x, y, x + w, y + h))


# ------------------------------------------------------------------ #
# 注册 dispatcher 处理器
# ------------------------------------------------------------------ #

def register_screenshot_handler(dispatcher) -> None:
    """注册截图标注动作到 dispatcher"""
    from fuguang.models.binding import ActionType, KeyBinding
    from fuguang.ui.screenshot_overlay import ScreenshotOverlay
    from fuguang.ui.screenshot_editor import AnnotationEditor
    from PyQt5.QtWidgets import QApplication

    def handle_screenshot(_binding: KeyBinding) -> None:
        """处理截图标注：先选区域，再编辑标注"""
        app = QApplication.instance()
        if not app:
            return

        # 第一步：区域选择 overlay
        overlay = ScreenshotOverlay()

        def on_region(x: int, y: int, w: int, h: int):
            # 第二步：标注编辑器
            editor = AnnotationEditor(x, y, w, h)
            editor.show()

        overlay.region_selected.connect(on_region)
        overlay.cancelled.connect(lambda: overlay.deleteLater())
        overlay.start()

    dispatcher.register_handler(ActionType.SCREENSHOT, handle_screenshot)
