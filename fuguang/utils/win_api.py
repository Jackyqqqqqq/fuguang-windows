"""Windows API 封装"""

from __future__ import annotations

import ctypes
import ctypes.wintypes
import os
import sys
from pathlib import Path


# ------------------------------------------------------------------ #
# 单实例锁
# ------------------------------------------------------------------ #

MUTEX_NAME = "Global\\FuguangApp_SingleInstance"


def ensure_single_instance() -> bool:
    """尝试获取全局 mutex，失败表示已有实例在运行"""
    try:
        handle = ctypes.windll.kernel32.CreateMutexW(
            None,  # lpMutexAttributes
            True,  # bInitialOwner
            MUTEX_NAME,
        )
        if handle and ctypes.windll.kernel32.GetLastError() == 0:
            return True  # 新实例
        return False
    except Exception:
        return True  # 容错：允许启动


def activate_existing_instance() -> bool:
    """向已有实例发送激活信号（通过 WM_COPYDATA）"""
    try:
        hwnd = ctypes.windll.user32.FindWindowW("FuguangMainWindow", None)
        if hwnd:
            ctypes.windll.user32.ShowWindow(hwnd, 5)  # SW_SHOW
            ctypes.windll.user32.SetForegroundWindow(hwnd)
            return True
    except Exception:
        pass
    return False


# ------------------------------------------------------------------ #
# 开机自启
# ------------------------------------------------------------------ #

AUTORUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def set_autostart(enable: bool, exe_path: Optional[str] = None) -> None:
    """通过注册表设置/取消开机自启"""
    import winreg
    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            AUTORUN_KEY,
            0,
            winreg.KEY_SET_VALUE,
        )
    except OSError:
        key = winreg.CreateKey(winreg.HKEY_CURRENT_USER, AUTORUN_KEY)

    if enable:
        if exe_path is None:
            exe_path = sys.executable
        winreg.SetValueEx(key, "Fuguang", 0, winreg.REG_SZ, exe_path)
    else:
        try:
            winreg.DeleteValue(key, "Fuguang")
        except OSError:
            pass
    winreg.CloseKey(key)


def is_autostart_enabled() -> bool:
    """检查开机自启是否已启用"""
    import winreg
    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            AUTORUN_KEY,
            0,
            winreg.KEY_READ,
        )
        try:
            winreg.QueryValueEx(key, "Fuguang")
            return True
        except OSError:
            return False
        finally:
            winreg.CloseKey(key)
    except OSError:
        return False


# ------------------------------------------------------------------ #
# 文件/路径操作
# ------------------------------------------------------------------ #


def start_file(path: str) -> None:
    """用默认关联程序打开文件/文件夹/URL"""
    os.startfile(path)


# ------------------------------------------------------------------ #
# 获取特殊目录
# ------------------------------------------------------------------ #

USER32 = ctypes.windll.user32
SHCORE = ctypes.windll.shell32
KERNEL32 = ctypes.windll.kernel32


def get_desktop_path() -> str:
    """获取当前用户桌面路径"""
    buf = ctypes.create_unicode_buffer(ctypes.wintypes.MAX_PATH)
    SHCORE.SHGetFolderPathW(0, 0, 0, 0, buf)
    return buf.value
