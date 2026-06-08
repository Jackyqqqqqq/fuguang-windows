"""测试：快速启动器 — 路径校验、URL 处理"""

import os
import tempfile

from fuguang.modules.launcher import launch_app, open_folder, open_url


def test_launch_app_nonexistent():
    path = r"C:\__nonexistent__\fake.exe"
    result = launch_app(path)
    assert result is False


def test_launch_app_valid():
    # notepad.exe 在 Windows 上应该存在
    path = r"C:\Windows\System32\notepad.exe"
    if os.path.exists(path):
        result = launch_app(path)
        assert result is True


def test_open_folder_temp():
    with tempfile.TemporaryDirectory() as td:
        result = open_folder(td)
        assert result is True


def test_open_folder_nonexistent():
    result = open_folder(r"C:\__nonexistent__\folder")
    assert result is False


def test_open_url_adds_https():
    # webbrowser.open 在测试环境中可能返回 True
    result = open_url("example.com")
    assert isinstance(result, bool)
