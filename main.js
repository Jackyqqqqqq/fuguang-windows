const { app, BrowserWindow, globalShortcut, Tray, Menu, ipcMain, clipboard, screen, dialog, shell, nativeImage } = require('electron');
const path = require('path');
const Store = require('electron-store');
const { autoUpdater } = require('electron-updater');

// ========== 配置存储 ==========
const store = new Store({
  defaults: {
    theme: 'dark',
    keys: {},
    clipboardHistory: [],
    maxClipboardHistory: 100,
    autoStart: false,
    startMinimized: true,
    checkUpdate: false,
    showNotifications: true,
    screenshotHotkey: 'Alt+Q',
    clipboardHotkey: 'Alt+V',
    panelHotkey: 'Alt+Space',
    imageHotkey: 'Alt+P',
    accentColor: '#38bdf8'
  }
});

// 系统默认按键绑定
const defaultKeys = {
  Q: { name: '截图', type: 'tool', icon: '📷', tool: 'screenshot' },
  W: { name: '微信', type: 'app', icon: '💬' },
  E: { name: 'Edge', type: 'app', icon: '🌐' },
  R: { name: '资源管理器', type: 'app', icon: '📁' },
  T: { name: '终端', type: 'app', icon: '⌨️' },
  Y: { name: '音乐', type: 'app', icon: '🎵' },
  A: { name: 'VS Code', type: 'app', icon: '📝' },
  S: { name: '搜索', type: 'app', icon: '🔍' },
  D: { name: '下载', type: 'folder', icon: '📥' },
  F: { name: '文档', type: 'folder', icon: '📄' },
  G: { name: 'Google', type: 'web', icon: '🔍' },
  H: { name: 'GitHub', type: 'web', icon: '🐙' },
  Z: { name: '桌面', type: 'folder', icon: '🖥️' },
  X: { name: '剪贴板', type: 'tool', icon: '📋', tool: 'clipboard' },
  C: { name: '计算器', type: 'app', icon: '🧮' },
  B: { name: '壁纸模糊', type: 'command', icon: '🎨' },
  V: { name: 'VS Code', type: 'app', icon: '📝' },
};

// ========== 全局状态 ==========
let mainWindow = null;
let panelWindow = null;
let tray = null;
let isQuitting = false;
let lastClipboardContent = '';
let clipboardHistory = store.get('clipboardHistory') || [];

// ========== 窗口创建 ==========
function createMainWindow() {
  if (mainWindow && !mainWindow.isDestroyed()) {
    mainWindow.show();
    return mainWindow;
  }

  const { width, height } = screen.getPrimaryDisplay().workAreaSize;
  
  mainWindow = new BrowserWindow({
    width: 1100,
    height: 720,
    minWidth: 900,
    minHeight: 600,
    x: Math.round((width - 1100) / 2),
    y: Math.round((height - 720) / 2),
    show: false,
    frame: false,
    titleBarStyle: 'hidden',
    backgroundColor: '#0b1120',
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      preload: path.join(__dirname, 'preload.js'),
      webSecurity: false
    },
    icon: (() => {
      try {
        const icoPath = path.join(__dirname, 'assets', 'icon.ico');
        const fs = require('fs');
        return fs.existsSync(icoPath) ? icoPath : undefined;
      } catch (e) { return undefined; }
    })()
  });

  mainWindow.loadFile(path.join(__dirname, 'src', 'index.html'));

  if (process.argv.includes('--dev')) {
    mainWindow.webContents.openDevTools();
  }

  mainWindow.once('ready-to-show', () => {
    if (!store.get('startMinimized')) {
      mainWindow.show();
    }
  });

  mainWindow.on('close', (e) => {
    if (!isQuitting) {
      e.preventDefault();
      mainWindow.hide();
    }
  });

  mainWindow.on('closed', () => {
    mainWindow = null;
  });

  return mainWindow;
}

// 创建悬浮面板窗口
function createPanelWindow() {
  if (panelWindow && !panelWindow.isDestroyed()) {
    panelWindow.show();
    panelWindow.focus();
    refreshPanel();
    return panelWindow;
  }

  const cursor = screen.getCursorScreenPoint();
  const display = screen.getDisplayNearestPoint(cursor);
  const { width: sw, height: sh } = display.workAreaSize;
  
  const pw = 520;
  const ph = 640;
  const x = Math.round(cursor.x - pw / 2);
  const y = Math.round(cursor.y - 100);
  const finalX = Math.max(display.workArea.x, Math.min(x, display.workArea.x + sw - pw));
  const finalY = Math.max(display.workArea.y, Math.min(y, display.workArea.y + sh - ph));

  panelWindow = new BrowserWindow({
    width: pw,
    height: ph,
    x: finalX,
    y: finalY,
    show: false,
    frame: false,
    resizable: false,
    movable: false,
    alwaysOnTop: true,
    skipTaskbar: true,
    transparent: true,
    backgroundColor: '#00000000',
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      preload: path.join(__dirname, 'preload.js')
    }
  });

  panelWindow.loadFile(path.join(__dirname, 'src', 'panel.html'));

  panelWindow.once('ready-to-show', () => {
    panelWindow.show();
    panelWindow.focus();
  });

  panelWindow.on('blur', () => {
    panelWindow.hide();
  });

  panelWindow.on('closed', () => {
    panelWindow = null;
  });

  return panelWindow;
}

// 刷新面板数据
function refreshPanel() {
  if (panelWindow && !panelWindow.isDestroyed()) {
    panelWindow.webContents.send('panel-refresh', store.store);
  }
}

// ========== 系统托盘 ==========
function createTray() {
  try {
    const fs = require('fs');
    const iconPath = path.join(__dirname, 'assets', 'tray.png');
    
    if (fs.existsSync(iconPath)) {
      tray = new Tray(iconPath);
    } else {
      const icoPath = path.join(__dirname, 'assets', 'icon.ico');
      if (fs.existsSync(icoPath)) {
        tray = new Tray(icoPath);
      } else {
        const emptyImage = nativeImage.createEmpty();
        tray = new Tray(emptyImage);
      }
    }
  } catch (err) {
    console.warn('创建托盘图标失败:', err.message);
    try {
      tray = new Tray(nativeImage.createEmpty());
    } catch (e) {
      console.error('无法创建托盘:', e.message);
      return;
    }
  }
  
  tray.setToolTip('浮光 — 浮光掠影，效率随行');
  
  const contextMenu = Menu.buildFromTemplate([
    {
      label: '打开控制面板',
      click: () => {
        createMainWindow();
        mainWindow.show();
      }
    },
    {
      label: '截图',
      click: () => takeScreenshot()
    },
    {
      label: '剪贴板历史',
      click: () => showClipboardPanel()
    },
    { type: 'separator' },
    {
      label: '设置',
      click: () => {
        createMainWindow();
        mainWindow.show();
        mainWindow.webContents.send('navigate-to', 'settings');
      }
    },
    { type: 'separator' },
    {
      label: '检查更新',
      click: () => checkForUpdates(true)
    },
    { type: 'separator' },
    {
      label: '退出',
      click: () => {
        isQuitting = true;
        app.quit();
      }
    }
  ]);
  
  tray.setContextMenu(contextMenu);
  
  tray.on('click', () => {
    createMainWindow();
    mainWindow.show();
  });
  
  tray.on('double-click', () => {
    createPanelWindow();
  });
}

// ========== 全局快捷键 ==========
function registerGlobalShortcuts() {
  try {
    const success = globalShortcut.register('Alt+Space', () => {
      togglePanel();
    });
    if (!success) {
      console.warn('Alt+Space 快捷键注册失败');
    }
  } catch (err) {
    console.error('快捷键注册失败:', err.message);
  }
}

function togglePanel() {
  if (panelWindow && panelWindow.isVisible()) {
    panelWindow.hide();
  } else {
    createPanelWindow();
  }
}

// ========== 执行按键绑定 ==========
function executeKeyBinding(config) {
  switch (config.type) {
    case 'app':
      if (config.path) shell.openPath(config.path);
      break;
    case 'folder':
      if (config.path) shell.openPath(config.path);
      break;
    case 'web':
      if (config.url) shell.openExternal(config.url);
      break;
    case 'command':
      if (config.command) {
        const { exec } = require('child_process');
        exec(config.command, { windowsHide: true });
      }
      break;
    case 'tool':
      if (config.tool === 'screenshot') takeScreenshot();
      else if (config.tool === 'clipboard') showClipboardPanel();
      else if (config.tool === 'images') showImageProcessor();
      else if (config.tool === 'main') showMainWindow();
      break;
  }

  if (mainWindow && !mainWindow.isDestroyed()) {
    mainWindow.webContents.send('binding-executed', config);
  }
  
  // 执行后关闭面板
  if (panelWindow && !panelWindow.isDestroyed()) {
    panelWindow.hide();
  }
}

// ========== 截图选区器 ==========
let selectorWindow = null;

function createSelectorWindow(imgPath) {
  if (selectorWindow && !selectorWindow.isDestroyed()) {
    selectorWindow.close();
  }

  const { width, height } = screen.getPrimaryDisplay().workAreaSize;
  
  selectorWindow = new BrowserWindow({
    width: width,
    height: height,
    x: 0,
    y: 0,
    show: false,
    frame: false,
    resizable: false,
    movable: false,
    alwaysOnTop: true,
    skipTaskbar: true,
    transparent: true,
    backgroundColor: '#00000000',
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      preload: path.join(__dirname, 'preload.js')
    }
  });

  selectorWindow.loadFile(path.join(__dirname, 'src', 'selector.html'), {
    query: { imgPath: encodeURIComponent(imgPath) }
  });

  selectorWindow.once('ready-to-show', () => {
    selectorWindow.show();
    selectorWindow.focus();
  });

  selectorWindow.on('closed', () => {
    selectorWindow = null;
  });

  return selectorWindow;
}

// ========== 截图功能 ==========
async function takeScreenshot() {
  try {
    const screenshot = require('screenshot-desktop');
    const fs = require('fs');
    const os = require('os');
    
    const tempDir = path.join(os.tmpdir(), 'fuguang-screenshots');
    if (!fs.existsSync(tempDir)) {
      fs.mkdirSync(tempDir, { recursive: true });
    }
    
    const timestamp = Date.now();
    const imgPath = path.join(tempDir, `screenshot-${timestamp}.png`);
    
    // 截图前隐藏浮光窗口，避免被截入
    if (mainWindow && !mainWindow.isDestroyed()) mainWindow.hide();
    if (panelWindow && !panelWindow.isDestroyed()) panelWindow.hide();
    
    // 给一点延迟确保窗口已隐藏
    await new Promise(r => setTimeout(r, 200));
    
    await screenshot({ filename: imgPath, format: 'png' });
    
    // 打开选区器窗口
    createSelectorWindow(imgPath);
  } catch (err) {
    console.error('截图失败:', err);
    dialog.showErrorBox('截图失败', err.message);
  }
}

// ========== 剪贴板历史 ==========
function startClipboardWatcher() {
  setInterval(() => {
    const text = clipboard.readText();
    const image = clipboard.readImage();
    
    if (text && text !== lastClipboardContent && text.length > 0) {
      lastClipboardContent = text;
      addToClipboardHistory({
        type: 'text',
        content: text,
        source: '剪贴板',
        timestamp: Date.now()
      });
    }
    
    if (!image.isEmpty()) {
      const imageHash = image.toDataURL().substring(0, 100);
      if (imageHash !== lastClipboardContent) {
        lastClipboardContent = imageHash;
        addToClipboardHistory({
          type: 'image',
          content: image.toDataURL(),
          source: '剪贴板',
          timestamp: Date.now()
        });
      }
    }
  }, 500);
}

function addToClipboardHistory(item) {
  if (clipboardHistory.length > 0) {
    const last = clipboardHistory[0];
    if (last.content === item.content) return;
  }
  
  clipboardHistory.unshift(item);
  const max = store.get('maxClipboardHistory') || 100;
  if (clipboardHistory.length > max) {
    clipboardHistory = clipboardHistory.slice(0, max);
  }
  
  store.set('clipboardHistory', clipboardHistory);
  
  [mainWindow, panelWindow].forEach(win => {
    if (win && !win.isDestroyed()) {
      win.webContents.send('clipboard-updated', clipboardHistory);
    }
  });
}

function showClipboardPanel() {
  if (!mainWindow || mainWindow.isDestroyed()) {
    createMainWindow();
  }
  mainWindow.show();
  mainWindow.webContents.send('navigate-to', 'clipboard');
  mainWindow.webContents.send('clipboard-updated', clipboardHistory);
}

function showMainWindow() {
  if (!mainWindow || mainWindow.isDestroyed()) {
    createMainWindow();
  }
  mainWindow.show();
  mainWindow.focus();
}

function showImageProcessor() {
  if (!mainWindow || mainWindow.isDestroyed()) {
    createMainWindow();
  }
  mainWindow.show();
  mainWindow.webContents.send('navigate-to', 'images');
}

// ========== IPC 通信 ==========
ipcMain.handle('get-store', (event, key) => store.get(key));
ipcMain.handle('set-store', (event, key, value) => { store.set(key, value); return true; });
ipcMain.handle('get-all-store', () => store.store);

ipcMain.handle('select-file', async (event, options) => {
  const result = await dialog.showOpenDialog(mainWindow, { properties: ['openFile'], ...options });
  return result;
});

ipcMain.handle('select-folder', async () => {
  const result = await dialog.showOpenDialog(mainWindow, { properties: ['openDirectory'] });
  return result;
});

ipcMain.handle('select-files', async (event, options) => {
  const result = await dialog.showOpenDialog(mainWindow, { properties: ['openFile', 'multiSelections'], ...options });
  return result;
});

ipcMain.handle('execute-binding', (event, config) => {
  executeKeyBinding(config);
  return true;
});

ipcMain.handle('save-binding', (event, key, config) => {
  const keys = store.get('keys') || {};
  keys[key] = config;
  store.set('keys', keys);
  refreshPanel();
  return true;
});

ipcMain.handle('delete-binding', (event, key) => {
  const keys = store.get('keys') || {};
  delete keys[key];
  store.set('keys', keys);
  refreshPanel();
  return true;
});

ipcMain.handle('get-clipboard-history', () => clipboardHistory);
ipcMain.handle('clear-clipboard-history', () => {
  clipboardHistory = clipboardHistory.filter(item => item.starred);
  store.set('clipboardHistory', clipboardHistory);
  [mainWindow, panelWindow].forEach(win => {
    if (win && !win.isDestroyed()) {
      win.webContents.send('clipboard-updated', clipboardHistory);
    }
  });
  return true;
});

ipcMain.handle('delete-clipboard-item', (event, index) => {
  if (index >= 0 && index < clipboardHistory.length) {
    clipboardHistory.splice(index, 1);
    store.set('clipboardHistory', clipboardHistory);
    [mainWindow, panelWindow].forEach(win => {
      if (win && !win.isDestroyed()) {
        win.webContents.send('clipboard-updated', clipboardHistory);
      }
    });
  }
  return true;
});

ipcMain.handle('copy-to-clipboard', (event, text) => {
  clipboard.writeText(text);
  return true;
});

ipcMain.handle('write-image-to-clipboard', (event, imagePath) => {
  try {
    const image = nativeImage.createFromPath(imagePath);
    clipboard.writeImage(image);
    return true;
  } catch (e) {
    return false;
  }
});

ipcMain.handle('open-external', (event, url) => { shell.openExternal(url); return true; });
ipcMain.handle('open-path', (event, filePath) => { shell.openPath(filePath); return true; });

ipcMain.handle('minimize-window', () => { if (mainWindow) mainWindow.minimize(); });
ipcMain.handle('maximize-window', () => {
  if (mainWindow) {
    if (mainWindow.isMaximized()) mainWindow.unmaximize();
    else mainWindow.maximize();
  }
});
ipcMain.handle('selector-done', (event, result) => {
  if (result && result.imgPath) {
    // 复制到剪贴板
    if (result.copyToClipboard) {
      try {
        const image = nativeImage.createFromPath(result.imgPath);
        clipboard.writeImage(image);
      } catch (e) {
        console.error('复制到剪贴板失败:', e);
      }
    }
    // 添加到剪贴板历史
    addToClipboardHistory({
      type: 'image',
      content: result.imgPath,
      source: '截图工具',
      timestamp: Date.now()
    });
    // 发送到主窗口显示
    if (mainWindow && !mainWindow.isDestroyed()) {
      mainWindow.show();
      mainWindow.webContents.send('screenshot-taken', result.imgPath);
    }
  }
  // 关闭选区器
  if (selectorWindow && !selectorWindow.isDestroyed()) {
    selectorWindow.close();
    selectorWindow = null;
  }
  return true;
});

ipcMain.handle('save-screenshot-result', (event, dataURL) => {
  try {
    const fs = require('fs');
    const os = require('os');
    const tempDir = path.join(os.tmpdir(), 'fuguang-screenshots');
    if (!fs.existsSync(tempDir)) fs.mkdirSync(tempDir, { recursive: true });
    const imgPath = path.join(tempDir, `screenshot-${Date.now()}.png`);
    const base64 = dataURL.replace(/^data:image\/png;base64,/, '');
    fs.writeFileSync(imgPath, Buffer.from(base64, 'base64'));
    return { success: true, imgPath };
  } catch (err) {
    console.error('保存截图结果失败:', err);
    return { success: false, error: err.message };
  }
});

ipcMain.handle('close-window', () => { if (mainWindow) mainWindow.hide(); });

ipcMain.handle('set-auto-start', (event, enable) => {
  app.setLoginItemSettings({ openAtLogin: enable, openAsHidden: true });
  store.set('autoStart', enable);
  return true;
});

ipcMain.handle('process-images', async (event, files, options) => {
  try {
    const sharp = require('sharp');
    const fs = require('fs');
    const path = require('path');
    const results = [];
    
    for (const file of files) {
      let pipeline = sharp(file);
      if (options.width || options.height) {
        pipeline = pipeline.resize({
          width: options.width ? parseInt(options.width) : undefined,
          height: options.height ? parseInt(options.height) : undefined,
          fit: options.fit || 'inside',
          withoutEnlargement: options.withoutEnlargement || false
        });
      }
      const format = options.format || 'png';
      const outputDir = options.outputDir || require('os').homedir();
      const baseName = path.basename(file, path.extname(file));
      const outputPath = path.join(outputDir, `${baseName}.${format}`);
      
      if (format === 'jpg' || format === 'jpeg') {
        await pipeline.jpeg({ quality: options.quality || 90 }).toFile(outputPath);
      } else if (format === 'webp') {
        await pipeline.webp({ quality: options.quality || 90 }).toFile(outputPath);
      } else {
        await pipeline.toFile(outputPath);
      }
      results.push(outputPath);
    }
    return { success: true, files: results };
  } catch (err) {
    return { success: false, error: err.message };
  }
});

ipcMain.handle('get-file-icon', async (event, filePath) => {
  try {
    const icon = await app.getFileIcon(filePath, { size: 'large' });
    if (icon && !icon.isEmpty()) {
      return { success: true, dataURL: icon.toDataURL() };
    }
    return { success: false, error: '无法提取图标' };
  } catch (err) {
    console.error('提取图标失败:', err);
    return { success: false, error: err.message };
  }
});

// ========== 应用生命周期 ==========
function initApp() {
  // 首次启动：如果 keys 为空，写入系统默认绑定
  const keys = store.get('keys') || {};
  if (Object.keys(keys).length === 0) {
    store.set('keys', defaultKeys);
  }
  
  createMainWindow();
  createTray();
  registerGlobalShortcuts();
  startClipboardWatcher();
  
  if (store.get('autoStart')) {
    app.setLoginItemSettings({ openAtLogin: true, openAsHidden: true });
  }
  
  // 启动后检查更新（非开发模式且用户开启自动检查）
  if (!process.argv.includes('--dev') && store.get('checkUpdate') !== false) {
    setTimeout(() => checkForUpdates(false), 3000);
  }
}

if (app.isReady()) {
  initApp();
} else {
  app.on('ready', initApp);
}

app.on('window-all-closed', () => {});
app.on('before-quit', () => { isQuitting = true; });
app.on('activate', () => { createMainWindow(); mainWindow.show(); });
app.on('will-quit', () => { 
  try { globalShortcut.unregisterAll(); } catch (e) {}
});

const gotTheLock = app.requestSingleInstanceLock();
if (!gotTheLock) {
  app.quit();
} else {
  app.on('second-instance', (event, commandLine, workingDirectory) => {
    if (mainWindow) {
      if (mainWindow.isMinimized()) mainWindow.restore();
      mainWindow.show();
      mainWindow.focus();
    }
  });
}


// ========== 自动更新 ==========
function checkForUpdates(manual = false) {
  if (process.argv.includes('--dev')) {
    if (manual) dialog.showMessageBox({ type: 'info', title: '浮光', message: '开发模式下不支持自动更新检查。' });
    return;
  }
  
  // 检查 publish 配置是否已设置
  const publishConfig = require('./package.json').build?.publish;
  const isConfigured = publishConfig && publishConfig.owner !== 'YOUR_GITHUB_USERNAME';
  
  if (!isConfigured) {
    if (manual) {
      dialog.showMessageBox({
        type: 'warning',
        title: '浮光',
        message: '自动更新尚未配置。\n\n请在 package.json 中将 build.publish.owner 替换为你的 GitHub 用户名，然后重新打包发布。',
        buttons: ['了解']
      });
    }
    console.log('[Update] Publish config not set, skipping update check');
    return;
  }
  
  if (manual) {
    dialog.showMessageBox({ type: 'info', title: '浮光', message: '正在检查更新...', buttons: ['好的'] });
  }
  
  autoUpdater.checkForUpdates().catch(err => {
    console.error('[Update] Check failed:', err.message);
    if (manual) {
      dialog.showMessageBox({ type: 'error', title: '浮光', message: '检查更新失败：' + err.message, buttons: ['关闭'] });
    }
  });
}

autoUpdater.on('checking-for-update', () => {
  console.log('[Update] Checking for update...');
});

autoUpdater.on('update-available', (info) => {
  console.log('[Update] Update available:', info.version);
  dialog.showMessageBox({
    type: 'info',
    title: '浮光 — 发现新版本',
    message: `新版本 ${info.version} 已发布，正在后台下载...`,
    detail: info.releaseNotes || '暂无更新说明',
    buttons: ['好的']
  });
});

autoUpdater.on('update-not-available', (info) => {
  console.log('[Update] Update not available, current is latest');
});

autoUpdater.on('error', (err) => {
  console.error('[Update] Error:', err.message);
});

autoUpdater.on('download-progress', (progressObj) => {
  let percent = Math.round(progressObj.percent);
  console.log(`[Update] Downloading: ${percent}%`);
});

autoUpdater.on('update-downloaded', (info) => {
  console.log('[Update] Update downloaded, ready to install');
  dialog.showMessageBox({
    type: 'info',
    title: '浮光 — 更新就绪',
    message: `新版本 ${info.version} 已下载完成。`,
    detail: '点击「立即安装」重启应用并应用更新。',
    buttons: ['立即安装', '稍后'],
    defaultId: 0
  }).then(({ response }) => {
    if (response === 0) {
      isQuitting = true;
      autoUpdater.quitAndInstall();
    }
  });
});
