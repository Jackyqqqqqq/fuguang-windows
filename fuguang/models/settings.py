"""应用设置数据模型"""

from dataclasses import dataclass, field, asdict


@dataclass
class ModuleToggles:
    """各功能模块开关"""
    launcher: bool = True
    screenshot: bool = True
    clipboard: bool = True
    image_batch: bool = True
    wallpaper: bool = True


@dataclass
class AppSettings:
    """应用全局设置"""
    theme: str = "dark"                         # "light" | "dark"
    autostart: bool = False                     # 开机自启
    panel_hotkey: str = "ctrl+`"               # 控制面板快捷键
    clipboard_max: int = 200                    # 剪贴板历史上限
    modules: ModuleToggles = field(default_factory=ModuleToggles)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["modules"] = asdict(self.modules)
        return d

    @classmethod
    def from_dict(cls, data: dict) -> "AppSettings":
        mod_data = data.get("modules", {})
        return cls(
            theme=data.get("theme", "dark"),
            autostart=data.get("autostart", False),
            panel_hotkey=data.get("panel_hotkey", "ctrl+`"),
            clipboard_max=data.get("clipboard_max", 200),
            modules=ModuleToggles(
                launcher=mod_data.get("launcher", True),
                screenshot=mod_data.get("screenshot", True),
                clipboard=mod_data.get("clipboard", True),
                image_batch=mod_data.get("image_batch", True),
                wallpaper=mod_data.get("wallpaper", True),
            ),
        )
