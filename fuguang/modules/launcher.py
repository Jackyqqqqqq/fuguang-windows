"""快速启动器 — 启动应用、打开文件夹、打开网页"""

from __future__ import annotations

import logging
import os
import webbrowser

from fuguang.engine.dispatcher import Dispatcher
from fuguang.models.binding import KeyBinding, ActionType

logger = logging.getLogger(__name__)


def launch_app(path: str) -> bool:
    """启动应用程序"""
    if not os.path.exists(path):
        logger.error(f"应用路径不存在: {path}")
        return False
    try:
        os.startfile(path)
        logger.info(f"已启动: {path}")
        return True
    except Exception:
        logger.exception(f"启动应用失败: {path}")
        return False


def open_folder(path: str) -> bool:
    """打开文件夹"""
    expanded = os.path.expandvars(os.path.expanduser(path))
    if not os.path.exists(expanded):
        logger.error(f"文件夹不存在: {expanded}")
        return False
    try:
        os.startfile(expanded)
        logger.info(f"已打开文件夹: {expanded}")
        return True
    except Exception:
        logger.exception(f"打开文件夹失败: {expanded}")
        return False


def open_url(url: str) -> bool:
    """在默认浏览器打开网页"""
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    try:
        webbrowser.open(url)
        logger.info(f"已打开网页: {url}")
        return True
    except Exception:
        logger.exception(f"打开网页失败: {url}")
        return False


def register_launcher_handler(dispatcher: Dispatcher) -> None:
    """注册启动器相关动作处理器"""

    def handle_launch(binding: KeyBinding) -> None:
        """处理启动器类动作（接收完整 KeyBinding 对象）"""
        target = binding.target
        action = binding.action

        if action == ActionType.LAUNCH_APP:
            launch_app(target)
        elif action == ActionType.OPEN_FOLDER:
            open_folder(target)
        elif action == ActionType.OPEN_URL:
            open_url(target)

    dispatcher.register_handler(ActionType.LAUNCH_APP, handle_launch)
    dispatcher.register_handler(ActionType.OPEN_FOLDER, handle_launch)
    dispatcher.register_handler(ActionType.OPEN_URL, handle_launch)
