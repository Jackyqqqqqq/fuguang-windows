const { contextBridge, ipcRenderer } = require('electron');

// ========== 安全桥接：暴露安全的API给渲染进程 ==========
contextBridge.exposeInMainWorld('electronAPI', {
  // 配置读写
  getStore: (key) => ipcRenderer.invoke('get-store', key),
  setStore: (key, value) => ipcRenderer.invoke('set-store', key, value),
  getAllStore: () => ipcRenderer.invoke('get-all-store'),

  // 文件选择
  selectFile: (options) => ipcRenderer.invoke('select-file', options),
  selectFolder: () => ipcRenderer.invoke('select-folder'),
  selectFiles: (options) => ipcRenderer.invoke('select-files', options),

  // 按键绑定
  executeBinding: (config) => ipcRenderer.invoke('execute-binding', config),
  saveBinding: (key, config) => ipcRenderer.invoke('save-binding', key, config),
  deleteBinding: (key) => ipcRenderer.invoke('delete-binding', key),

  // 截图选区器
  selectorDone: (result) => ipcRenderer.invoke('selector-done', result),
  saveScreenshotResult: (dataURL) => ipcRenderer.invoke('save-screenshot-result', dataURL),

  // 剪贴板
  getClipboardHistory: () => ipcRenderer.invoke('get-clipboard-history'),
  clearClipboardHistory: () => ipcRenderer.invoke('clear-clipboard-history'),
  deleteClipboardItem: (index) => ipcRenderer.invoke('delete-clipboard-item', index),
  copyToClipboard: (text) => ipcRenderer.invoke('copy-to-clipboard', text),
  writeImageToClipboard: (imagePath) => ipcRenderer.invoke('write-image-to-clipboard', imagePath),

  // 系统操作
  openExternal: (url) => ipcRenderer.invoke('open-external', url),
  openPath: (filePath) => ipcRenderer.invoke('open-path', filePath),
  minimizeWindow: () => ipcRenderer.invoke('minimize-window'),
  maximizeWindow: () => ipcRenderer.invoke('maximize-window'),
  closeWindow: () => ipcRenderer.invoke('close-window'),
  setAutoStart: (enable) => ipcRenderer.invoke('set-auto-start', enable),

  // 图片处理
  processImages: (files, options) => ipcRenderer.invoke('process-images', files, options),

  // 文件图标提取
  getFileIcon: (filePath) => ipcRenderer.invoke('get-file-icon', filePath),

  // 事件监听
  onNavigateTo: (callback) => ipcRenderer.on('navigate-to', callback),
  onClipboardUpdated: (callback) => ipcRenderer.on('clipboard-updated', callback),
  onBindingExecuted: (callback) => ipcRenderer.on('binding-executed', callback),
  onScreenshotTaken: (callback) => ipcRenderer.on('screenshot-taken', callback),
  onPanelRefresh: (callback) => ipcRenderer.on('panel-refresh', callback),
  removeAllListeners: (channel) => ipcRenderer.removeAllListeners(channel)
});
