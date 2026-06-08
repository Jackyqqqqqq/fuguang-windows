"""配置管理 — JSON 文件读写 + 默认值 + 迁移"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Optional

from fuguang.models.binding import KeyBinding, ActionType
from fuguang.models.settings import AppSettings


class ConfigManager:
    """管理 config.json：绑定列表 + 应用设置"""

    CONFIG_VERSION = "1.0.0"

    def __init__(self, config_dir: Optional[Path] = None) -> None:
        if config_dir is None:
            config_dir = Path(os.environ.get("FUGUANG_CONFIG_DIR", Path.home() / ".fuguang"))
        self.config_dir = config_dir
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.config_path = self.config_dir / "config.json"

        self.bindings: list[KeyBinding] = []
        self.settings: AppSettings = AppSettings()

        self._load()

    # ------------------------------------------------------------------ #
    # 加载 / 保存
    # ------------------------------------------------------------------ #

    def _load(self) -> None:
        if not self.config_path.exists():
            self._init_defaults()
            self.save()
            return

        try:
            raw = json.loads(self.config_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            self._init_defaults()
            self.save()
            return

        # 迁移旧版本配置
        migrated = False
        if raw.get("version") != self.CONFIG_VERSION:
            raw = self._migrate(raw)
            migrated = True

        self.bindings = [
            KeyBinding.from_dict(b)
            for b in raw.get("bindings", [])
        ]
        self.settings = AppSettings.from_dict(raw.get("settings", {}))

        if migrated:
            self.save()

    def save(self) -> None:
        data = {
            "version": self.CONFIG_VERSION,
            "bindings": [b.to_dict() for b in self.bindings],
            "settings": self.settings.to_dict(),
        }
        self.config_path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def _init_defaults(self) -> None:
        """初始化默认绑定（空列表，用户自行配置）+ 默认设置"""
        self.bindings = []
        self.settings = AppSettings()

    def _migrate(self, raw: dict) -> dict:
        """处理配置版本迁移"""
        old_version = raw.get("version", "0.0.0")
        # 目前只有 1.0.0，未来版本在此扩展
        raw["version"] = self.CONFIG_VERSION
        return raw

    # ------------------------------------------------------------------ #
    # 绑定 CRUD
    # ------------------------------------------------------------------ #

    def add_binding(self, binding: KeyBinding) -> None:
        self.bindings.append(binding)
        self.save()

    def update_binding(self, binding_id: str, **kwargs) -> Optional[KeyBinding]:
        for b in self.bindings:
            if b.id == binding_id:
                for k, v in kwargs.items():
                    if hasattr(b, k):
                        setattr(b, k, v)
                self.save()
                return b
        return None

    def remove_binding(self, binding_id: str) -> bool:
        before = len(self.bindings)
        self.bindings = [b for b in self.bindings if b.id != binding_id]
        if len(self.bindings) < before:
            self.save()
            return True
        return False

    def get_binding(self, binding_id: str) -> Optional[KeyBinding]:
        for b in self.bindings:
            if b.id == binding_id:
                return b
        return None

    def get_binding_by_key(self, key_combo: str) -> Optional[KeyBinding]:
        for b in self.bindings:
            if b.key_combo == key_combo and b.enabled:
                return b
        return None

    def get_enabled_bindings(self) -> list[KeyBinding]:
        return [b for b in self.bindings if b.enabled]

    # ------------------------------------------------------------------ #
    # 设置
    # ------------------------------------------------------------------ #

    def update_settings(self, **kwargs) -> None:
        for k, v in kwargs.items():
            if k == "modules" and isinstance(v, dict):
                for mk, mv in v.items():
                    if hasattr(self.settings.modules, mk):
                        setattr(self.settings.modules, mk, mv)
            elif hasattr(self.settings, k):
                setattr(self.settings, k, v)
        self.save()

    def is_module_enabled(self, module_name: str) -> bool:
        if hasattr(self.settings.modules, module_name):
            return getattr(self.settings.modules, module_name)
        return True
