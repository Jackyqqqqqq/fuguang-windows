"""主题管理"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from PyQt5.QtWidgets import QApplication

_THEME_DIR = Path(__file__).resolve().parents[2] / "resources" / "themes"


def _load_qss(name: str) -> str:
    path = _THEME_DIR / name
    if path.exists():
        return path.read_text(encoding="utf-8")
    return ""


DARK_QSS = _load_qss("dark.qss")


def apply_theme(app: "QApplication", theme: str) -> None:
    if theme == "dark":
        app.setStyleSheet(DARK_QSS)
    else:
        app.setStyleSheet("")
