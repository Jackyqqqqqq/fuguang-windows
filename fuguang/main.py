"""浮光软件主入口 — 系统托盘 + 后台常驻 + 生命周期管理"""

from __future__ import annotations

import ctypes
import logging
import sys
from ctypes import wintypes

from PyQt5.QtCore import Qt, QAbstractNativeEventFilter
from PyQt5.QtGui import QIcon
from PyQt5.QtWidgets import QApplication, QMainWindow

from fuguang import __version__
from fuguang.config import ConfigManager
from fuguang.engine.hotkey import HotkeyManager
from fuguang.engine.dispatcher import Dispatcher
from fuguang.modules.launcher import register_launcher_handler
from fuguang.modules.theme import apply_theme
from fuguang.ui.tray import TrayManager, _create_default_icon
from fuguang.utils import win_api


def _setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
        ],
    )


class WinMessageWindow(QMainWindow):
    """隐藏窗口 — 承载 Windows 原生消息循环, 接管 WM_HOTKEY"""
    def __init__(self, hotkey_mgr: HotkeyManager):
        super().__init__()
        self.setWindowTitle("FuguangMainWindow")
        self.hotkey_mgr = hotkey_mgr
        self.hotkey_mgr.set_hwnd(int(self.winId()))
        self.hide()

    def nativeEvent(self, eventType, message):
        if eventType == b"windows_generic_MSG":
            msg = wintypes.MSG.from_address(int(message))
            if msg.message == 0x0312:  # WM_HOTKEY
                self.hotkey_mgr.handle_win32_hotkey(msg.wParam)
                return True, 0
        return super().nativeEvent(eventType, message)


class FuguangApp:
    """浮光软件应用程序"""

    def __init__(self) -> None:
        self._app = QApplication(sys.argv)
        self._app.setApplicationName("Fuguang")
        self._app.setApplicationVersion(__version__)
        self._app.setQuitOnLastWindowClosed(False)  # 关闭窗口不退出

        # 设置默认图标（用于 fallback）
        self._app.setWindowIcon(_create_default_icon(64))

        # 配置
        self._config = ConfigManager()

        # 快捷键引擎
        self._hotkey_mgr = HotkeyManager()
        # 隐藏消息窗口 — 让 RegisterHotKey 真正生效
        self._msg_win = WinMessageWindow(self._hotkey_mgr)
        self._dispatcher = Dispatcher(self._config, self._hotkey_mgr)

        # 系统托盘
        self._tray = TrayManager()
        self._tray.show_panel_requested.connect(self._on_show_panel)
        self._tray.show_settings_requested.connect(self._on_show_settings)
        self._tray.quit_requested.connect(self._on_quit)

        # 窗口引用
        self._panel: object = None
        self._settings_window: object = None

        # 注册模块处理器
        self._register_modules()

        # 应用主题
        apply_theme(self._app, self._config.settings.theme)

        # 加载快捷键
        self._dispatcher.reload_all()

        logging.info(f"浮光软件 v{__version__} 已启动")

        # 启动气泡提示
        self._tray.show_message(
            "浮光软件",
            "已在后台运行\n右键托盘图标打开设置",
        )

    def _register_modules(self) -> None:
        """注册各功能模块的动作处理器"""
        register_launcher_handler(self._dispatcher)
        from fuguang.modules.screenshot import register_screenshot_handler
        register_screenshot_handler(self._dispatcher)
        from fuguang.modules.clipboard import register_clipboard_handler
        register_clipboard_handler(self._dispatcher, self._config.settings.clipboard_max)
        from fuguang.modules.image_batch import register_image_batch_handler
        register_image_batch_handler(self._dispatcher)
        from fuguang.modules.wallpaper import register_wallpaper_handler
        register_wallpaper_handler(self._dispatcher)
        # 控制面板切换
        from fuguang.models.binding import ActionType
        def toggle_panel(_b): self._on_show_panel()
        self._dispatcher.register_handler(ActionType.TOGGLE_PANEL, toggle_panel)

    def _on_show_panel(self) -> None:
        """显示控制面板"""
        if self._panel is None:
            from fuguang.ui.panel import ControlPanel
            self._panel = ControlPanel(self._config, self._dispatcher)
            self._panel.destroyed.connect(lambda: setattr(self, "_panel", None))
        self._panel.show()
        self._panel.raise_()
        self._panel.activateWindow()

    def _on_show_settings(self) -> None:
        """显示设置窗口"""
        if self._settings_window is None:
            from fuguang.ui.settings_window import SettingsWindow
            self._settings_window = SettingsWindow(self._config, self._dispatcher)
            self._settings_window.destroyed.connect(lambda: setattr(self, "_settings_window", None))
        self._settings_window.show()
        self._settings_window.raise_()
        self._settings_window.activateWindow()

    def _on_quit(self) -> None:
        """退出应用"""
        logging.info("正在退出...")
        self._hotkey_mgr.unregister_all()
        self._tray.hide()
        self._app.quit()

    def run(self) -> None:
        self._tray.show()
        sys.exit(self._app.exec())


# ------------------------------------------------------------------ #
# 入口
# ------------------------------------------------------------------ #

def main() -> None:
    _setup_logging()

    # 单实例锁
    if not win_api.ensure_single_instance():
        logging.info("检测到已有实例运行，尝试激活现有窗口后退出")
        win_api.activate_existing_instance()
        sys.exit(0)

    # 开机自启对齐
    if win_api.is_autostart_enabled():
        logging.info("开机自启已启用")

    app = FuguangApp()
    app.run()


if __name__ == "__main__":
    main()
