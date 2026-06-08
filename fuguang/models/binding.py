"""按键绑定数据模型"""

from dataclasses import dataclass, field, asdict
from enum import StrEnum
from typing import Optional
import uuid


class ActionType(StrEnum):
    """绑定动作类型"""
    LAUNCH_APP = "launch_app"       # 启动应用
    OPEN_FOLDER = "open_folder"     # 打开文件夹
    OPEN_URL = "open_url"           # 打开网页
    SCREENSHOT = "screenshot"       # 截图标注
    CLIPBOARD_PANEL = "clipboard_panel"  # 剪贴板面板
    IMAGE_BATCH = "image_batch"     # 批量图片处理
    WALLPAPER_BLUR = "wallpaper_blur"  # 壁纸模糊
    TOGGLE_PANEL = "toggle_panel"   # 切换控制面板


ACTION_LABELS: dict[ActionType, str] = {
    ActionType.LAUNCH_APP: "启动应用",
    ActionType.OPEN_FOLDER: "打开文件夹",
    ActionType.OPEN_URL: "打开网页",
    ActionType.SCREENSHOT: "截图标注",
    ActionType.CLIPBOARD_PANEL: "剪贴板面板",
    ActionType.IMAGE_BATCH: "批量图片处理",
    ActionType.WALLPAPER_BLUR: "壁纸模糊",
    ActionType.TOGGLE_PANEL: "切换控制面板",
}

# 无需额外参数的动作类型
PARAMLESS_ACTIONS: set[ActionType] = {
    ActionType.SCREENSHOT,
    ActionType.CLIPBOARD_PANEL,
    ActionType.IMAGE_BATCH,
    ActionType.WALLPAPER_BLUR,
    ActionType.TOGGLE_PANEL,
}


@dataclass
class KeyBinding:
    """单个按键绑定"""
    key_combo: str                          # 快捷键如 "ctrl+shift+w"
    action: ActionType                      # 动作类型
    target: str = ""                        # 动作目标 (应用路径/文件夹/URL)
    description: str = ""                   # 用户自定义描述
    enabled: bool = True                    # 是否启用
    id: str = field(default_factory=lambda: f"bind_{uuid.uuid4().hex[:8]}")

    def to_dict(self) -> dict:
        d = asdict(self)
        d["action"] = self.action.value
        return d

    @classmethod
    def from_dict(cls, data: dict) -> "KeyBinding":
        return cls(
            id=data.get("id", f"bind_{uuid.uuid4().hex[:8]}"),
            key_combo=data["key_combo"],
            action=ActionType(data["action"]),
            target=data.get("target", ""),
            description=data.get("description", ""),
            enabled=data.get("enabled", True),
        )

    @property
    def is_paramless(self) -> bool:
        """是否无需额外参数 (如截图、剪贴板面板)"""
        return self.action in PARAMLESS_ACTIONS


# 38 键位预设 (A-Z, 0-9, 两个功能键)
PRESET_KEYS: list[str] = [
    # 字母键 A-Z (26)
    *[chr(c) for c in range(ord("a"), ord("z") + 1)],
    # 数字键 0-9 (10)
    *[str(i) for i in range(10)],
    # 功能键 (2)
    "f1", "f2",
]

assert len(PRESET_KEYS) == 38, f"预设键位数量应为38，实际为 {len(PRESET_KEYS)}"
