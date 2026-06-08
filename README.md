# 浮光软件 (Fuguang)

> 一键直达 · 全局响应 · 高度可定制

Windows 平台的效率工具集，灵感源自 macOS 浮光软件。

## 功能

| 模块 | 说明 |
|------|------|
| 快速启动器 | 一键启动应用 / 打开文件夹 / 打开网页，绑定到任意 38 个键盘按键 |
| 智能截图标注 | 区域截图 → 序号/高亮/箭头/矩形标注 → 一键换色 → 保存/复制 |
| 剪贴板管理 | 自动记录复制历史，快捷键唤出弹窗，搜索过滤，双击粘贴 |
| 批量图片处理 | 拖拽导入 → 统一缩放 / 格式转换 → 一键导出 |
| 壁纸模糊 | 一键模糊当前桌面壁纸 |
| 深色/浅色主题 | 毛玻璃质感深色主题 |
| 控制面板 | Spotlight 风格悬浮窗，38 键位可视化网格 |

## 运行

```powershell
pip install -r requirements.txt
python -m fuguang.main
```

## 打包

```powershell
pyinstaller build.spec
```

## 技术栈

- Python 3.11+
- PyQt5（GUI）
- Pillow（图像处理）
- keyboard（全局热键）
- pywin32（Windows API）
- SQLite（数据持久化）
