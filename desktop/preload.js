const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('nikoDesktop', {
  onCursorMove(callback) {
    ipcRenderer.on('niko:cursor', (_event, point) => callback(point));
  },
  onInteractionChange(callback) {
    ipcRenderer.on('niko:interaction', (_event, enabled) => callback(enabled));
  },
  onSitChange(callback) {
    ipcRenderer.on('niko:sit', (_event, sitting) => callback(sitting));
  },
  onTalkShortcut(callback) {
    ipcRenderer.on('niko:talk-shortcut', () => callback());
  },
  setSitting(sitting) {
    ipcRenderer.send('niko:set-sitting', Boolean(sitting));
  },
  resizeAvatar(direction) {
    ipcRenderer.send('niko:resize-avatar', direction === 'larger' ? 'larger' : 'smaller');
  },
  listScreenWindows() {
    return ipcRenderer.invoke('niko:list-screen-windows');
  },
  armScreenCapture(sourceId) {
    return ipcRenderer.invoke('niko:arm-screen-capture', String(sourceId));
  },
  disarmScreenCapture(sourceId) {
    return ipcRenderer.invoke('niko:disarm-screen-capture', sourceId ? String(sourceId) : '');
  },
  readScreenImage(sourceId, dataUrl) {
    return ipcRenderer.invoke('niko:read-screen-image', String(sourceId), String(dataUrl));
  },
  chooseApp() {
    return ipcRenderer.invoke('niko:choose-app');
  },
  chooseFolder() {
    return ipcRenderer.invoke('niko:choose-folder');
  },
});
