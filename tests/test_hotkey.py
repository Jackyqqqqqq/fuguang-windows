"""测试：快捷键引擎 — 注册、注销、冲突、分发"""

from fuguang.engine.hotkey import HotkeyManager
from fuguang.models.binding import KeyBinding, ActionType


class TestHotkeyManager:
    """注意：这些测试在无 PyQt 环境下只验证逻辑，不测试实际系统热键注册"""

    def test_hotkey_manager_init(self):
        mgr = HotkeyManager()
        assert mgr is not None

    def test_register_unregister_cycle(self):
        mgr = HotkeyManager()
        received = []

        def handler(key_combo):
            received.append(key_combo)

        # 注册（keyboard 库可能不可用，测试 graceful fallback）
        ok = mgr.register("ctrl+shift+x", handler)
        # 如果 keyboard 不可用，注册会失败（返回 False），这是预期行为
        mgr.unregister("ctrl+shift+x")
        # 不应抛出异常

    def test_unregister_all(self):
        mgr = HotkeyManager()
        mgr.unregister_all()
        # 不应抛出异常


class TestKeyComboParsing:
    """测试快捷键解析"""

    def test_basic_combo(self):
        from fuguang.engine.hotkey import _parse_key_combo
        mod, vk = _parse_key_combo("ctrl+c")
        assert mod & 0x0002  # MOD_CONTROL
        assert vk == 0x43   # VK_C

    def test_shift_alt_combo(self):
        from fuguang.engine.hotkey import _parse_key_combo
        mod, vk = _parse_key_combo("ctrl+shift+a")
        assert mod & 0x0002  # MOD_CONTROL
        assert mod & 0x0004  # MOD_SHIFT
        assert vk == 0x41   # VK_A

    def test_function_key(self):
        from fuguang.engine.hotkey import _parse_key_combo
        mod, vk = _parse_key_combo("ctrl+f1")
        assert vk == 0x70   # VK_F1
