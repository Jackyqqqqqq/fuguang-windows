"""快捷键 → 动作分发器"""

from __future__ import annotations

import logging
from typing import Optional

from fuguang.config import ConfigManager
from fuguang.engine.hotkey import HotkeyManager, HotkeyCallback
from fuguang.models.binding import KeyBinding, ActionType
from collections.abc import Callable

KeyBindingCallback = Callable[[KeyBinding], None]

logger = logging.getLogger(__name__)


class Dispatcher:
    """接收全局热键回调，查表分发到对应功能模块"""

    def __init__(self, config: ConfigManager, hotkey_mgr: HotkeyManager) -> None:
        self._config = config
        self._hotkey_mgr = hotkey_mgr

        # 动作处理器（模块实现注入）
        self._handlers: dict[ActionType, KeyBindingCallback] = {}

    # ------------------------------------------------------------------ #
    # 注册动作处理器
    # ------------------------------------------------------------------ #

    def register_handler(self, action: ActionType, handler: KeyBindingCallback) -> None:
        """注册动作处理器（模块自行调用）"""
        self._handlers[action] = handler

    # ------------------------------------------------------------------ #
    # 快捷键管理
    # ------------------------------------------------------------------ #

    def reload_all(self) -> None:
        """重新加载所有快捷键（绑定变更后调用）"""
        self._hotkey_mgr.unregister_all()
        self._register_current_bindings()

    def _register_current_bindings(self) -> None:
        """注册所有启用的绑定"""
        for binding in self._config.get_enabled_bindings():
            if self._config.is_module_enabled(binding.action.value):
                ok = self._hotkey_mgr.register(
                    binding.key_combo,
                    self._on_hotkey,
                )
                if not ok:
                    logger.warning(f"注册快捷键失败: {binding.key_combo}")

    # ------------------------------------------------------------------ #
    # 热键回调
    # ------------------------------------------------------------------ #

    def _on_hotkey(self, key_combo: str) -> None:
        """全局热键回调入口"""
        binding = self._config.get_binding_by_key(key_combo)
        if binding is None:
            return

        if not self._config.is_module_enabled(binding.action.value):
            return

        self.dispatch(binding)

    def dispatch(self, binding: KeyBinding) -> None:
        """根据绑定触发的动作"""
        handler = self._handlers.get(binding.action)
        if handler:
            try:
                handler(binding)
            except Exception:
                logger.exception(f"执行动作失败: {binding.action} ({binding.key_combo})")
        else:
            logger.warning(f"未注册的动作处理器: {binding.action}")
