"""资源路径管理 — 兼容开发环境和 PyInstaller 打包"""

from __future__ import annotations

import sys
from pathlib import Path


def _base_dir() -> Path:
    """返回资源根目录"""
    if getattr(sys, "frozen", False):
        # PyInstaller 打包后
        return Path(sys.executable).parent
    else:
        # 开发环境
        return Path(__file__).resolve().parents[2]


def icon_path(name: str) -> str:
    """返回图标文件的绝对路径"""
    path = _base_dir() / "resources" / "icons" / name
    if path.exists():
        return str(path)
    return str(_base_dir() / "resources" / "icons" / "app.png")


def theme_qss_path(name: str) -> str:
    """返回 QSS 主题文件的绝对路径"""
    return str(_base_dir() / "resources" / "themes" / name)
