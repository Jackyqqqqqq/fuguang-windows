"""全局快捷键注册/注销引擎 — keyboard 库为主，RegisterHotKey 为备"""

from __future__ import annotations

import ctypes
import threading
from collections.abc import Callable
from typing import Optional


# ------------------------------------------------------------------ #
# 回调类型
# ------------------------------------------------------------------ #

HotkeyCallback = Callable[[str], None]  # 接收 key_combo 参数


# ------------------------------------------------------------------ #
# 键盘库底层 hook 方案
# ------------------------------------------------------------------ #

class KeyboardEngine:
    """基于 keyboard 库的全局热键"""

    def __init__(self) -> None:
        self._hooks: dict[str, HotkeyCallback] = {}
        self._lock = threading.Lock()

    def register(self, key_combo: str, callback: HotkeyCallback) -> bool:
        """注册全局热键，返回是否成功"""
        try:
            import keyboard
            with self._lock:
                if key_combo in self._hooks:
                    self.unregister(key_combo)
                keyboard.add_hotkey(key_combo, lambda k=key_combo: callback(k))
                self._hooks[key_combo] = callback
            return True
        except ImportError:
            return False
        except Exception:
            return False

    def unregister(self, key_combo: str) -> bool:
        """注销全局热键"""
        try:
            import keyboard
            with self._lock:
                keyboard.remove_hotkey(key_combo)
                self._hooks.pop(key_combo, None)
            return True
        except Exception:
            return False

    def unregister_all(self) -> None:
        """注销所有热键"""
        try:
            import keyboard
            with self._lock:
                keyboard.unhook_all_hotkeys()
                self._hooks.clear()
        except Exception:
            pass


# ------------------------------------------------------------------ #
# RegisterHotKey 原生备选方案
# ------------------------------------------------------------------ #

WM_HOTKEY = 0x0312
MOD_MAP = {
    "alt": 0x0001,   # MOD_ALT
    "ctrl": 0x0002,  # MOD_CONTROL
    "shift": 0x0004, # MOD_SHIFT
    "win": 0x0008,   # MOD_WIN
}

VK_MAP: dict[str, int] = {}
for c in range(ord("a"), ord("z") + 1):
    VK_MAP[chr(c)] = c - ord("a") + 0x41  # 'a' → VK_A = 0x41
for i in range(10):
    VK_MAP[str(i)] = 0x30 + i             # '0' → VK_0 = 0x30

# 功能键
VK_MAP.update({
    "f1": 0x70, "f2": 0x71, "f3": 0x72, "f4": 0x73,
    "f5": 0x74, "f6": 0x75, "f7": 0x76, "f8": 0x77,
    "f9": 0x78, "f10": 0x79, "f11": 0x7A, "f12": 0x7B,
    "`": 0xC0, "-": 0xBD, "=": 0xBB, "[": 0xDB, "]": 0xDD,
    ";": 0xBA, "'": 0xDE, ",": 0xBC, ".": 0xBE, "/": 0xBF,
    "\\": 0xDC, "space": 0x20, "tab": 0x09,
})
VK_MAP.update({f"f{k}": 0x6F + k for k in range(1, 13)})


def _parse_key_combo(key_combo: str) -> tuple[int, int]:
    """解析快捷键字符串为 (modifiers, vk)"""
    parts = key_combo.lower().split("+")
    mod = 0
    vk = 0
    for p in parts:
        p = p.strip()
        if p in MOD_MAP:
            mod |= MOD_MAP[p]
        elif p in VK_MAP:
            vk = VK_MAP[p]
        else:
            vk = ord(p.upper())
    return mod, vk


class Win32HotkeyEngine:
    """基于 RegisterHotKey 的备选引擎（需 Windows 消息循环）"""

    def __init__(self) -> None:
        self._hooks: dict[int, HotkeyCallback] = {}  # id → callback
        self._key_ids: dict[str, int] = {}  # key_combo → id
        self._next_id = 1

    def register(self, key_combo: str, callback: HotkeyCallback, hwnd: int) -> bool:
        """注册全局热键（需要窗口句柄）"""
        mod, vk = _parse_key_combo(key_combo)
        if vk == 0:
            return False

        hid = self._next_id
        self._next_id += 1
        user32 = ctypes.windll.user32
        result = user32.RegisterHotKey(hwnd, hid, mod, vk)
        if result:
            self._hooks[hid] = callback
            self._key_ids[key_combo] = hid
            return True
        return False

    def unregister(self, key_combo: str, hwnd: int) -> bool:
        hid = self._key_ids.pop(key_combo, None)
        if hid is None:
            return False
        ctypes.windll.user32.UnregisterHotKey(hwnd, hid)
        self._hooks.pop(hid, None)
        return True

    def unregister_all(self, hwnd: int) -> None:
        for hid in list(self._key_ids.values()):
            ctypes.windll.user32.UnregisterHotKey(hwnd, hid)
        self._hooks.clear()
        self._key_ids.clear()

    def dispatch(self, hid: int) -> None:
        callback = self._hooks.get(hid)
        if callback:
            # 反查 key_combo
            for kc, _id in self._key_ids.items():
                if _id == hid:
                    callback(kc)
                    return


# ------------------------------------------------------------------ #
# 统一接口
# ------------------------------------------------------------------ #


class HotkeyManager:
    """统一的快捷键管理接口 — 智能双引擎"""

    def __init__(self) -> None:
        self._engine = KeyboardEngine()
        self._win32 = Win32HotkeyEngine()
        self._hwnd: int = 0
        self._using_win32 = False
        self._combo_keys: set[str] = set()  # 键盘库管理的组合键
        self._single_keys: set[str] = set()  # Win32 管理的单键

    def set_hwnd(self, hwnd: int) -> None:
        self._hwnd = hwnd
        import logging
        logging.getLogger(__name__).info(f"HotkeyManager bound to hwnd: {hwnd}")

    def register(self, key_combo: str, callback: HotkeyCallback) -> bool:
        """注册全局热键 — 单键走 Win32 原生, 组合键走 keyboard 库"""
        has_plus = "+" in key_combo

        if not has_plus:
            # 单键（如 F1, W, ` 等）用 RegisterHotKey 更可靠
            if self._hwnd != 0:
                ok = self._win32.register(key_combo, callback, self._hwnd)
                if ok:
                    self._single_keys.add(key_combo)
                    return True

        # 组合键走 keyboard 库，失败则回退 Win32
        ok = self._engine.register(key_combo, callback)
        if ok:
            self._combo_keys.add(key_combo)
            return True

        # keyboard 库失败，回退到 Win32
        if self._hwnd != 0 and has_plus:
            ok2 = self._win32.register(key_combo, callback, self._hwnd)
            if ok2:
                self._single_keys.add(key_combo)
                return True

        return False

    def unregister(self, key_combo: str) -> bool:
        if key_combo in self._single_keys:
            self._single_keys.discard(key_combo)
            return self._win32.unregister(key_combo, self._hwnd)
        self._combo_keys.discard(key_combo)
        return self._engine.unregister(key_combo)

    def unregister_all(self) -> None:
        if self._hwnd != 0:
            self._win32.unregister_all(self._hwnd)
        self._single_keys.clear()
        self._engine.unregister_all()
        self._combo_keys.clear()

    def handle_win32_hotkey(self, hid: int) -> None:
        """处理 Windows WM_HOTKEY 消息（由主窗口 nativeEvent 调用）"""
        self._win32.dispatch(hid)
