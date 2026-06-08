"""剪贴板历史管理器"""

from __future__ import annotations

import hashlib
import logging
import sqlite3
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fuguang.models.binding import KeyBinding, ActionType

logger = logging.getLogger(__name__)

DEFAULT_DB_PATH = Path.home() / ".fuguang" / "clipboard.db"


class ClipboardStore:
    """SQLite 持久化存储"""

    def __init__(self, db_path: str | None = None, max_entries: int = 200) -> None:
        self._max_entries = max_entries
        if db_path:
            self._db_path = db_path
        else:
            DEFAULT_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
            self._db_path = str(DEFAULT_DB_PATH)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._db_path)
        conn.execute("PRAGMA journal_mode=WAL")
        return conn

    def _init_db(self) -> None:
        conn = self._connect()
        conn.execute("""
            CREATE TABLE IF NOT EXISTS clipboard_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content_type TEXT NOT NULL,
                text_content TEXT,
                image_path TEXT,
                summary TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                pinned INTEGER DEFAULT 0
            )
        """)
        conn.commit()
        conn.close()

    def add_text(self, text: str) -> int:
        conn = self._connect()
        summary = text[:200].replace("\n", " ")
        cur = conn.execute(
            "INSERT INTO clipboard_history (content_type, text_content, summary, created_at, pinned) "
            "VALUES (?, ?, ?, ?, 0)",
            ("text", text, summary, datetime.now(timezone.utc).isoformat()),
        )
        conn.commit()
        eid = cur.lastrowid or 0
        conn.close()
        self._trim()
        return eid

    def get_history(self, limit: int | None = None) -> list[dict]:
        if limit is None:
            limit = self._max_entries
        conn = self._connect()
        rows = conn.execute(
            "SELECT id, content_type, text_content, image_path, summary, created_at, pinned "
            "FROM clipboard_history ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        conn.close()
        keys = ["id", "content_type", "text_content", "image_path", "summary", "created_at", "pinned"]
        return [dict(zip(keys, row)) for row in rows]

    def get_entry(self, entry_id: int) -> dict | None:
        conn = self._connect()
        row = conn.execute(
            "SELECT id, content_type, text_content, image_path, summary, created_at, pinned "
            "FROM clipboard_history WHERE id = ?",
            (entry_id,),
        ).fetchone()
        conn.close()
        if row:
            keys = ["id", "content_type", "text_content", "image_path", "summary", "created_at", "pinned"]
            return dict(zip(keys, row))
        return None

    def pin(self, entry_id: int) -> None:
        conn = self._connect()
        conn.execute("UPDATE clipboard_history SET pinned = 1 WHERE id = ?", (entry_id,))
        conn.commit()
        conn.close()

    def clear(self) -> None:
        conn = self._connect()
        conn.execute("DELETE FROM clipboard_history")
        conn.commit()
        conn.close()

    def _trim(self) -> None:
        conn = self._connect()
        count = conn.execute("SELECT COUNT(*) FROM clipboard_history").fetchone()[0]
        if count > self._max_entries:
            excess = count - self._max_entries
            conn.execute(
                "DELETE FROM clipboard_history WHERE id IN "
                "(SELECT id FROM clipboard_history WHERE pinned = 0 ORDER BY id ASC LIMIT ?)",
                (excess,),
            )
            conn.commit()
        conn.close()


class ClipboardManager(ClipboardStore):
    """剪贴板管理：包含监控功能"""

    def __init__(self, max_entries: int = 200, db_path: str | None = None) -> None:
        super().__init__(db_path=db_path, max_entries=max_entries)
        self._monitoring = False
        self._thread: threading.Thread | None = None
        self._last_hash: str = ""

    def start_monitoring(self) -> None:
        if self._monitoring:
            return
        self._monitoring = True
        self._thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._thread.start()
        logger.info("clipboard monitor started")

    def stop_monitoring(self) -> None:
        self._monitoring = False
        if self._thread:
            self._thread.join(timeout=1.0)

    def _monitor_loop(self) -> None:
        while self._monitoring:
            try:
                self._check_clipboard()
            except Exception:
                pass
            time.sleep(0.5)

    def _check_clipboard(self) -> None:
        try:
            import win32clipboard
            win32clipboard.OpenClipboard()
            try:
                if win32clipboard.IsClipboardFormatAvailable(win32clipboard.CF_UNICODETEXT):
                    data = win32clipboard.GetClipboardData(win32clipboard.CF_UNICODETEXT)
                    if data:
                        h = hashlib.md5(data.encode("utf-8")).hexdigest()
                        if h != self._last_hash:
                            self._last_hash = h
                            self.add_text(data)
            finally:
                win32clipboard.CloseClipboard()
        except ImportError:
            pass
        except Exception:
            pass


# 注册 dispatcher
_clipboard_manager: ClipboardManager | None = None


def get_clipboard_manager() -> ClipboardManager:
    global _clipboard_manager
    if _clipboard_manager is None:
        _clipboard_manager = ClipboardManager()
    return _clipboard_manager


def register_clipboard_handler(dispatcher, max_entries: int = 200) -> None:
    global _clipboard_manager
    _clipboard_manager = ClipboardManager(max_entries)
    _clipboard_manager.start_monitoring()

    def handle_clipboard(_binding: KeyBinding) -> None:
        from fuguang.ui.clipboard_popup import ClipboardPopup
        popup = ClipboardPopup(_clipboard_manager)
        popup.show_and_focus()

    dispatcher.register_handler(ActionType.CLIPBOARD_PANEL, handle_clipboard)
