"""批量图片处理模块 — 导入/缩放/格式转换/导出"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from PIL import Image

logger = logging.getLogger(__name__)

# 支持的导出格式
EXPORT_FORMATS = {
    "PNG": "PNG",
    "JPEG": "JPEG",
    "BMP": "BMP",
    "WEBP": "WEBP",
}


@dataclass
class ImageItem:
    """单个待处理图片"""
    path: str
    thumbnail: Image.Image | None = None
    crop_rect: tuple[int, int, int, int] | None = None  # (x, y, w, h)
    rotation: int = 0  # 0, 90, 180, 270
    enabled: bool = True

    @property
    def filename(self) -> str:
        return os.path.basename(self.path)

    def load_thumb(self, size: tuple[int, int] = (128, 128)) -> Image.Image:
        try:
            img = Image.open(self.path)
            img.thumbnail(size, Image.LANCZOS)
            self.thumbnail = img
            return img
        except Exception as e:
            logger.error(f"加载缩略图失败: {self.path}: {e}")
            return Image.new("RGB", size, (128, 128, 128))


class BatchProcessor:
    """批量图片处理引擎"""

    def __init__(self):
        self.items: list[ImageItem] = []

    def add_files(self, paths: list[str]) -> int:
        """批量添加文件，返回成功添加的数量"""
        count = 0
        for p in paths:
            ext = os.path.splitext(p)[1].lower()
            if ext in (".png", ".jpg", ".jpeg", ".bmp", ".webp", ".gif"):
                self.items.append(ImageItem(path=p))
                count += 1
        return count

    def remove_item(self, index: int) -> None:
        if 0 <= index < len(self.items):
            self.items.pop(index)

    def clear(self) -> None:
        self.items.clear()

    def resize_all(self, width: int, height: int, keep_ratio: bool = True) -> int:
        """批量调整尺寸，返回成功数量"""
        count = 0
        for item in self.items:
            if not item.enabled:
                continue
            try:
                img = Image.open(item.path)
                if keep_ratio:
                    img.thumbnail((width, height), Image.LANCZOS)
                else:
                    img = img.resize((width, height), Image.LANCZOS)
                img.save(item.path)
                count += 1
            except Exception as e:
                logger.error(f"调整尺寸失败: {item.path}: {e}")
        return count

    def convert_all(self, target_format: str, output_dir: str, quality: int = 90) -> int:
        """批量转换格式并导出到指定目录，返回成功数量"""
        fmt = EXPORT_FORMATS.get(target_format.upper())
        if not fmt:
            logger.error(f"不支持的格式: {target_format}")
            return 0

        os.makedirs(output_dir, exist_ok=True)
        count = 0

        for item in self.items:
            if not item.enabled:
                continue
            try:
                img = Image.open(item.path)
                if img.mode in ("RGBA", "P") and fmt in ("JPEG",):
                    img = img.convert("RGB")

                base = os.path.splitext(os.path.basename(item.path))[0]
                ext = target_format.lower()
                out_path = os.path.join(output_dir, f"{base}.{ext}")

                save_kwargs = {}
                if fmt == "JPEG":
                    save_kwargs["quality"] = quality

                img.save(out_path, fmt, **save_kwargs)
                count += 1
            except Exception as e:
                logger.error(f"转换失败: {item.path}: {e}")

        return count

    def export_all(self, output_dir: str) -> int:
        """将处理后的图片统一导出到指定目录"""
        os.makedirs(output_dir, exist_ok=True)
        count = 0

        for item in self.items:
            if not item.enabled:
                continue
            try:
                img = Image.open(item.path)
                if item.rotation:
                    img = img.rotate(-item.rotation, expand=True)
                if item.crop_rect:
                    x, y, w, h = item.crop_rect
                    img = img.crop((x, y, x + w, y + h))

                out_path = os.path.join(output_dir, os.path.basename(item.path))
                img.save(out_path)
                count += 1
            except Exception as e:
                logger.error(f"导出失败: {item.path}: {e}")

        return count


# ------------------------------------------------------------------ #
# 注册 dispatcher 处理器
# ------------------------------------------------------------------ #

def register_image_batch_handler(dispatcher) -> None:
    from fuguang.models.binding import ActionType, KeyBinding

    def handle_image_batch(_binding: KeyBinding) -> None:
        from fuguang.ui.image_batch_window import ImageBatchWindow
        window = ImageBatchWindow()
        window.show()

    dispatcher.register_handler(ActionType.IMAGE_BATCH, handle_image_batch)
