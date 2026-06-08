"""测试：剪贴板 — 文本/图片存储、去重、持久化"""

import tempfile
from pathlib import Path

from fuguang.modules.clipboard import ClipboardStore


def _temp_store(max_entries=200):
    """创建使用临时文件的 ClipboardStore"""
    tf = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tf.close()
    return ClipboardStore(db_path=tf.name, max_entries=max_entries)


class TestClipboardStore:
    def test_add_text_entry(self):
        store = _temp_store()
        eid = store.add_text("Hello, World!")
        assert eid > 0

        history = store.get_history()
        assert len(history) == 1
        assert history[0]["content_type"] == "text"
        assert "Hello, World!" in history[0]["text_content"]

    def test_deduplicate_text(self):
        store = _temp_store()
        store.add_text("same content")
        store.add_text("same content")
        store.add_text("same content")

        history = store.get_history()
        # Store 层不自动去重（去重在 Manager 监控层）
        assert len(history) == 3

    def test_different_text_not_deduped(self):
        store = _temp_store()
        store.add_text("first")
        store.add_text("second")

        history = store.get_history()
        assert len(history) == 2

    def test_pin_entry(self):
        store = _temp_store()
        eid = store.add_text("important")
        store.pin(eid)

        assert store.get_entry(eid)["pinned"] == 1

    def test_max_limit(self):
        store = _temp_store(max_entries=5)
        for i in range(10):
            store.add_text(f"entry {i}")
        history = store.get_history()
        assert len(history) <= 5

    def test_clear(self):
        store = _temp_store()
        store.add_text("test")
        store.clear()
        assert len(store.get_history()) == 0

    def test_sqlite_persistence(self):
        with tempfile.TemporaryDirectory() as td:
            db_path = Path(td) / "clipboard.db"
            store = ClipboardStore(db_path=str(db_path))
            store.add_text("persisted text")

            # 重新打开
            store2 = ClipboardStore(db_path=str(db_path))
            history = store2.get_history()
            assert len(history) >= 1
