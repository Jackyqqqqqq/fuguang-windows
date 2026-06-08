"""测试：配置管理 — 读写、默认值、迁移"""

import json
import tempfile
from pathlib import Path

from fuguang.config import ConfigManager
from fuguang.models.binding import KeyBinding, ActionType


def test_config_init_creates_defaults():
    with tempfile.TemporaryDirectory() as td:
        cm = ConfigManager(config_dir=Path(td))
        assert cm.settings.theme == "dark"
        assert cm.settings.clipboard_max == 200
        assert cm.bindings == []
        assert Path(td, "config.json").exists()


def test_config_save_and_reload():
    with tempfile.TemporaryDirectory() as td:
        cm = ConfigManager(config_dir=Path(td))
        cm.settings.theme = "light"
        cm.settings.clipboard_max = 100
        cm.save()

        cm2 = ConfigManager(config_dir=Path(td))
        assert cm2.settings.theme == "light"
        assert cm2.settings.clipboard_max == 100


def test_add_and_remove_binding():
    with tempfile.TemporaryDirectory() as td:
        cm = ConfigManager(config_dir=Path(td))
        b = KeyBinding(
            key_combo="ctrl+shift+w",
            action=ActionType.LAUNCH_APP,
            target="C:\\app.exe",
            description="测试",
        )
        cm.add_binding(b)
        assert len(cm.bindings) == 1
        assert cm.bindings[0].key_combo == "ctrl+shift+w"

        cm.remove_binding(b.id)
        assert len(cm.bindings) == 0


def test_get_binding_by_key():
    with tempfile.TemporaryDirectory() as td:
        cm = ConfigManager(config_dir=Path(td))
        b = KeyBinding(key_combo="ctrl+a", action=ActionType.LAUNCH_APP)
        cm.add_binding(b)

        found = cm.get_binding_by_key("ctrl+a")
        assert found is not None
        assert found.id == b.id

        not_found = cm.get_binding_by_key("ctrl+z")
        assert not_found is None


def test_settings_update():
    with tempfile.TemporaryDirectory() as td:
        cm = ConfigManager(config_dir=Path(td))
        cm.update_settings(theme="light", autostart=True)
        assert cm.settings.theme == "light"
        assert cm.settings.autostart is True

        cm.update_settings(modules={"launcher": False})
        assert cm.settings.modules.launcher is False


def test_config_version_migration():
    with tempfile.TemporaryDirectory() as td:
        config_path = Path(td) / "config.json"
        config_path.write_text(json.dumps({
            "version": "0.5.0",
            "bindings": [],
            "settings": {"theme": "dark", "autostart": False},
        }))
        cm = ConfigManager(config_dir=Path(td))
        # 兼容旧版本
        data = json.loads(config_path.read_text())
        assert data["version"] == "1.0.0"  # 实际保存时更新了版本
