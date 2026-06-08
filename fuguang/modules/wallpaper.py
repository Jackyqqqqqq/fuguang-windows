"""壁纸模糊化模块"""

from __future__ import annotations

import ctypes
import logging
import os
import tempfile
from pathlib import Path

from PIL import Image, ImageFilter

logger = logging.getLogger(__name__)

SPI_GETDESKWALLPAPER = 0x0073
SPI_SETDESKWALLPAPER = 0x0014
SPIF_UPDATEINIFILE = 0x01
SPIF_SENDCHANGE = 0x02

_ORIGINAL_WALLPAPER: str | None = None


def get_current_wallpaper() -> str | None:
    """获取当前桌面壁纸路径"""
    buf = ctypes.create_unicode_buffer(260)
    result = ctypes.windll.user32.SystemParametersInfoW(
        SPI_GETDESKWALLPAPER, 260, buf, 0
    )
    if result and buf.value:
        return buf.value
    return None


def set_wallpaper(path: str) -> bool:
    """设置桌面壁纸"""
    result = ctypes.windll.user32.SystemParametersInfoW(
        SPI_SETDESKWALLPAPER,
        0,
        path,
        SPIF_UPDATEINIFILE | SPIF_SENDCHANGE,
    )
    return result != 0


def apply_blur(radius: int = 20) -> bool:
    """将当前壁纸模糊化"""
    global _ORIGINAL_WALLPAPER

    current = get_current_wallpaper()
    if not current:
        logger.error("无法获取当前壁纸")
        return False

    if not os.path.exists(current):
        logger.error(f"壁纸文件不存在: {current}")
        return False

    try:
        img = Image.open(current)
        _ORIGINAL_WALLPAPER = current

        blurred = img.filter(ImageFilter.GaussianBlur(radius=radius))

        # 保存到临时目录
        tmp_dir = Path(tempfile.gettempdir()) / "fuguang"
        tmp_dir.mkdir(parents=True, exist_ok=True)
        blurred_path = tmp_dir / "blurred_wallpaper.bmp"
        blurred.save(blurred_path, "BMP")

        return set_wallpaper(str(blurred_path))
    except Exception as e:
        logger.exception(f"壁纸模糊失败: {e}")
        return False


def restore_wallpaper() -> bool:
    """恢复原始壁纸"""
    global _ORIGINAL_WALLPAPER
    if _ORIGINAL_WALLPAPER and os.path.exists(_ORIGINAL_WALLPAPER):
        ok = set_wallpaper(_ORIGINAL_WALLPAPER)
        if ok:
            _ORIGINAL_WALLPAPER = None
        return ok
    return False


# ------------------------------------------------------------------ #
# 注册 dispatcher 处理器
# ------------------------------------------------------------------ #

def register_wallpaper_handler(dispatcher) -> None:
    from fuguang.models.binding import ActionType, KeyBinding

    def handle_wallpaper(_binding: KeyBinding) -> None:
        apply_blur()

    dispatcher.register_handler(ActionType.WALLPAPER_BLUR, handle_wallpaper)
