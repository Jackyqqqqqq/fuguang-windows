# 浮光 — 效率工具箱

> 浮光掠影，效率随行。一键直达的效率工具箱，专为 Windows 打造。

## 功能特性

- **全局快捷键启动器** — 将任意按键绑定到应用、文件夹、网页、命令，一键直达
- **智能截图标注** — 全屏选区 + 底部工具栏，支持矩形、箭头、圆形、椭圆、序号、文字、高亮、橡皮
- **浮光剪贴** — 自动记录剪贴板历史，支持收藏保护，快捷键呼出快速粘贴
- **批量图片处理** — 批量调整尺寸、格式转换、一键导出
- **壁纸模糊** — 一键模糊桌面壁纸
- **深色/浅色主题** — 一键切换，所有界面自动适配
- **自动更新** — 打包后支持自动检查新版本，一键更新

## 全局快捷键

| 快捷键 | 功能 |
|--------|------|
| `Alt + Space` | 打开悬浮面板 |
| `Alt + Q` | 截图标注 |
| `Alt + V` | 浮光剪贴 |
| `Alt + P` | 图片处理 |
| `Alt + ,` | 设置 |

## 快速开始

### 1. 安装依赖

```bash
# 确保已安装 Node.js 18+
node --version

# 安装项目依赖
npm install
```

### 2. 运行开发模式

```bash
npm run dev
```

### 3. 构建安装包

```bash
# 构建 Windows 安装包
npm run build:win
```

构建完成后，在 `dist/` 目录下找到：
- `浮光 Setup.exe` — 安装程序（推荐，支持自动更新）
- `浮光.exe` — 便携版（无需安装，直接运行）

## 分享给朋友

### 方法一：安装程序（推荐）

将 `dist/浮光 Setup.exe` 发送给朋友，双击安装即可。安装后程序会自动检查更新，有新版本时会提示下载安装。

### 方法二：便携版

将 `dist/浮光.exe` 发送给朋友，直接双击运行，无需安装。

**注意**：便携版不支持自动更新，建议长期使用的朋友选择安装程序版本。

## 自动更新配置

### 使用 GitHub Releases（推荐）

1. 在 GitHub 创建仓库，将本项目代码推送上去
2. 修改 `package.json` 中的 `build.publish.owner` 为你的 GitHub 用户名
3. 构建：`npm run build:win`
4. 在 GitHub 创建 Release，上传 `dist/` 目录中的 `.exe`、`.yml`、`.blockmap` 文件
5. 用户安装后，程序会自动检查 GitHub Releases 中的最新版本

```json
// package.json 中的 build 配置
"publish": {
  "provider": "github",
  "owner": "YOUR_GITHUB_USERNAME",  // <-- 替换为你的 GitHub 用户名
  "repo": "fuguang",
  "releaseType": "release"
}
```

### 更新提示行为

- **启动时自动检查**：默认开启，可在设置中关闭
- **手动检查**：右键托盘图标 → 检查更新
- **发现新版本**：弹出提示，后台自动下载
- **下载完成**：弹出安装提示，点击「立即安装」后重启应用

## 项目结构

```
fuguang/
├── main.js              # 主进程（窗口管理、快捷键、托盘、自动更新）
├── preload.js           # 安全桥接（渲染进程 ↔ 主进程）
├── package.json         # 项目配置
├── src/
│   ├── index.html       # 主界面（控制面板、截图、剪贴板、图片、设置）
│   ├── panel.html       # 悬浮面板（Alt+Space 呼出）
│   └── selector.html    # 截图选区器（全屏选区 + 标注工具栏）
├── assets/              # 图标资源
└── README.md            # 使用说明
```

## 技术栈

- **Electron** — 桌面应用框架
- **electron-store** — 本地配置持久化
- **electron-updater** — 自动更新
- **screenshot-desktop** — 截图功能
- **sharp** — 图片处理

## 开发模式

```bash
# 带开发者工具运行
npm run dev

# 普通运行
npm start
```

## 打包注意事项

1. 首次打包前需要准备图标文件 `assets/icon.ico`（256x256 最佳）
2. 如果没有图标，打包时会使用默认 Electron 图标
3. 安装程序版本支持自动更新，便携版不支持
4. 打包后体积较大是因为包含了 Electron 运行时和原生模块（sharp、screenshot-desktop）

## 许可证

MIT
