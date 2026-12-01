const { app, BrowserWindow, desktopCapturer, dialog, globalShortcut, ipcMain, net, powerMonitor, screen, session } = require('electron');
const fs = require('node:fs');
const path = require('node:path');

app.commandLine.appendSwitch('autoplay-policy', 'no-user-gesture-required');

let petWindow;
let chatWindow;
let cursorTimer;
let saveChatBoundsTimer;
let savePetBoundsTimer;
let interactive = false;
let sitting = false;
let finishingShutdown = false;
let screenCaptureSourceId = null;
let ocrWorkerPromise = null;
const rendererBuild = 'niko-extras-20261128-10';
let routinePreferences = { return_greeting: true, stretch_breaks: false, stretch_interval_minutes: 45, goodnight_enabled: false, goodnight_time: '22:00' };
let awaySince = null;
let lastStretchAt = Date.now();
let lastGoodnightDate = '';

function goodnightStatePath() {
  return path.join(app.getPath('userData'), 'niko-goodnight-date.txt');
}

function rememberGoodnightDate(dateKey) {
  lastGoodnightDate = dateKey;
  try {
    fs.mkdirSync(path.dirname(goodnightStatePath()), { recursive: true });
    fs.writeFileSync(goodnightStatePath(), dateKey, 'utf8');
  } catch { /* don't block Niko if Windows denies the optional routine state file */ }
}

function petPageUrl(reset = false) {
  return `http://127.0.0.1:8080/?desktop=1${reset ? '&reset=1' : ''}&build=${rendererBuild}`;
}

function clamp(value, min, max) {
  return Math.max(min, Math.min(max, value));
}

function setInteractive(value) {
  if (!petWindow || petWindow.isDestroyed()) return;
  interactive = value;
  petWindow.setResizable(interactive);
  petWindow.setIgnoreMouseEvents(!interactive, { forward: true });
  petWindow.setFocusable(interactive);
  if (interactive) {
    petWindow.show();
    petWindow.focus();
  } else {
    petWindow.showInactive();
  }
  petWindow.webContents.send('niko:interaction', interactive);
}

function setSitting(value) {
  sitting = value;
  if (petWindow && !petWindow.isDestroyed() && !petWindow.webContents.isLoading()) {
    petWindow.webContents.send('niko:sit', sitting);
  }
  savePetBoundsSoon();
}

function resizePetWindow(direction) {
  if (!petWindow || petWindow.isDestroyed() || !interactive) return;
  if (!['larger', 'smaller'].includes(direction)) return;
  const bounds = petWindow.getBounds();
  const area = screen.getDisplayMatching(bounds).workArea;
  const factor = direction === 'larger' ? 1.12 : 1 / 1.12;
  const width = clamp(Math.round(bounds.width * factor), Math.min(240, area.width), Math.min(900, area.width));
  const height = clamp(Math.round(bounds.height * factor), Math.min(360, area.height), Math.min(1200, area.height));
  const x = clamp(Math.round(bounds.x - (width - bounds.width) / 2), area.x, area.x + area.width - width);
  const y = clamp(bounds.y + bounds.height - height, area.y, area.y + area.height - height);
  petWindow.setBounds({ x, y, width, height });
  savePetBoundsSoon();
}

async function refreshRoutinePreferences() {
  try {
    const response = await net.fetch('http://127.0.0.1:8080/preferences');
    if (response.ok) routinePreferences = { ...routinePreferences, ...await response.json() };
  } catch { /* Niko may still be starting */ }
}

function sendRoutineEvent(eventName, awaySeconds = 0) {
  net.fetch('http://127.0.0.1:8080/desktop-event', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ event: eventName, awaySeconds }),
  }).catch(() => {});
}

function monitorDesktopRoutine() {
  const idleSeconds = powerMonitor.getSystemIdleTime();
  const now = Date.now();
  if (idleSeconds >= 120) {
    if (awaySince === null) awaySince = now - idleSeconds * 1000;
    lastStretchAt = now;
    return;
  }
  if (awaySince !== null) {
    const awaySeconds = Math.max(0, Math.floor((now - awaySince) / 1000));
    awaySince = null;
    if (awaySeconds >= 120 && routinePreferences.return_greeting) sendRoutineEvent('returned', awaySeconds);
    lastStretchAt = now;
    return;
  }
  if (idleSeconds >= 60) {
    lastStretchAt = now;
    return;
  }
  const localDate = new Date();
  const dateKey = `${localDate.getFullYear()}-${localDate.getMonth()}-${localDate.getDate()}`;
  const localTime = `${String(localDate.getHours()).padStart(2, '0')}:${String(localDate.getMinutes()).padStart(2, '0')}`;
  if (routinePreferences.goodnight_enabled && localTime >= routinePreferences.goodnight_time
      && lastGoodnightDate !== dateKey) {
    rememberGoodnightDate(dateKey);
    sendRoutineEvent('goodnight');
  }
  const interval = [30, 45, 60].includes(routinePreferences.stretch_interval_minutes)
    ? routinePreferences.stretch_interval_minutes : 45;
  if (routinePreferences.stretch_breaks && now - lastStretchAt >= interval * 60 * 1000) {
    sendRoutineEvent('stretch');
    lastStretchAt = now;
  }
}

ipcMain.on('niko:set-sitting', (_event, value) => setSitting(Boolean(value)));
ipcMain.on('niko:resize-avatar', (event, direction) => {
  if (petWindow && event.sender.id === petWindow.webContents.id) resizePetWindow(direction);
});

function isChatWindowEvent(event) {
  return Boolean(chatWindow && !chatWindow.isDestroyed() && event.sender.id === chatWindow.webContents.id);
}

function isScreenSourceId(value) {
  return typeof value === 'string' && /^window:[^:]+:[^:]+$/.test(value);
}

ipcMain.handle('niko:list-screen-windows', async (event) => {
  if (!isChatWindowEvent(event)) return [];
  try {
    const sources = await desktopCapturer.getSources({
      types: ['window'], thumbnailSize: { width: 0, height: 0 }, fetchWindowIcons: false,
    });
    return sources
      .filter((source) => isScreenSourceId(source.id) && source.name
        && !/(niko chat|windows security|credential manager|password|sign[- ]?in|lock screen|user account control)/i.test(source.name))
      .map((source) => ({ id: source.id, title: String(source.name).slice(0, 240) }));
  } catch {
    return [];
  }
});

ipcMain.handle('niko:choose-app', async (event) => {
  if (!isChatWindowEvent(event)) return null;
  const result = await dialog.showOpenDialog(chatWindow, {
    title: 'Choose an app Niko may open',
    properties: ['openFile'],
    filters: [{ name: 'Windows applications', extensions: ['exe'] }],
  });
  return result.canceled || !result.filePaths.length ? null : result.filePaths[0];
});

ipcMain.handle('niko:choose-folder', async (event) => {
  if (!isChatWindowEvent(event)) return null;
  const result = await dialog.showOpenDialog(chatWindow, {
    title: 'Choose the one folder Niko may search (read only)',
    properties: ['openDirectory'],
  });
  return result.canceled || !result.filePaths.length ? null : result.filePaths[0];
});

ipcMain.handle('niko:arm-screen-capture', async (event, sourceId) => {
  if (!isChatWindowEvent(event) || !isScreenSourceId(sourceId)) return false;
  try {
    const sources = await desktopCapturer.getSources({
      types: ['window'], thumbnailSize: { width: 0, height: 0 }, fetchWindowIcons: false,
    });
    if (!sources.some((source) => source.id === sourceId)) return false;
    screenCaptureSourceId = sourceId;
    return true;
  } catch {
    return false;
  }
});

ipcMain.handle('niko:disarm-screen-capture', (event, sourceId) => {
  if (!isChatWindowEvent(event)) return false;
  if (!sourceId || sourceId === screenCaptureSourceId) screenCaptureSourceId = null;
  return true;
});

async function recognizeWindowImage(dataUrl) {
  if (typeof dataUrl !== 'string' || !dataUrl.startsWith('data:image/jpeg;base64,') || dataUrl.length > 4_000_000) {
    throw new Error('The selected-window image was invalid or too large.');
  }
  if (!ocrWorkerPromise) {
    ocrWorkerPromise = Promise.resolve().then(() => {
      const { createWorker } = require('tesseract.js');
      return createWorker('eng', 1, {
        cachePath: path.join(app.getPath('userData'), 'screen-ocr-cache'),
      });
    }).catch((error) => {
      ocrWorkerPromise = null;
      throw error;
    });
  }
  const worker = await ocrWorkerPromise;
  const image = Buffer.from(dataUrl.slice(dataUrl.indexOf(',') + 1), 'base64');
  const result = await worker.recognize(image);
  return String(result.data.text || '').slice(0, 6000);
}

ipcMain.handle('niko:read-screen-image', async (event, sourceId, dataUrl) => {
  if (!isChatWindowEvent(event) || !screenCaptureSourceId || sourceId !== screenCaptureSourceId) {
    throw new Error('Screen reading is not enabled for that window.');
  }
  return recognizeWindowImage(dataUrl);
});

function petBoundsPath() {
  return path.join(app.getPath('userData'), 'niko-pet-window.json');
}

function initialPetBounds() {
  const primaryArea = screen.getPrimaryDisplay().workArea;
  const width = Math.min(420, primaryArea.width);
  const height = Math.min(720, primaryArea.height);
  try {
    const saved = JSON.parse(fs.readFileSync(petBoundsPath(), 'utf8'));
    if (Number.isFinite(saved.x) && Number.isFinite(saved.y)) {
      sitting = Boolean(saved.sitting);
      const savedWidth = Number.isFinite(saved.width) ? saved.width : width;
      const savedHeight = Number.isFinite(saved.height) ? saved.height : height;
      const display = screen.getDisplayMatching({ x: saved.x, y: saved.y, width: savedWidth, height: savedHeight });
      const area = display.workArea;
      const minWidth = Math.min(240, area.width);
      const minHeight = Math.min(360, area.height);
      const maxWidth = Math.min(900, area.width);
      const maxHeight = Math.min(1200, area.height);
      const restoredWidth = clamp(savedWidth, minWidth, maxWidth);
      const restoredHeight = clamp(savedHeight, minHeight, maxHeight);
      return {
        x: clamp(saved.x, area.x, area.x + area.width - restoredWidth),
        y: clamp(saved.y, area.y, area.y + area.height - restoredHeight),
        width: restoredWidth,
        height: restoredHeight,
      };
    }
  } catch { /* first run or a damaged position file; use the lower-right default */ }
  return defaultPetBounds();
}

function defaultPetBounds() {
  const primaryArea = screen.getPrimaryDisplay().workArea;
  const width = Math.min(420, primaryArea.width);
  const height = Math.min(720, primaryArea.height);
  return {
    x: primaryArea.x + primaryArea.width - width - 12,
    y: primaryArea.y + primaryArea.height - height,
    width,
    height,
  };
}

function recoverPet() {
  if (!petWindow || petWindow.isDestroyed()) return;
  interactive = false;
  sitting = true;
  petWindow.setResizable(false);
  petWindow.setIgnoreMouseEvents(true, { forward: true });
  petWindow.setFocusable(false);
  petWindow.setBounds(defaultPetBounds());
  petWindow.setAlwaysOnTop(true, 'floating');
  petWindow.showInactive();
  petWindow.loadURL(petPageUrl(true));
  savePetBoundsSoon();
}

function savePetBoundsSoon() {
  clearTimeout(savePetBoundsTimer);
  savePetBoundsTimer = setTimeout(() => {
    if (!petWindow || petWindow.isDestroyed()) return;
    try {
      fs.mkdirSync(path.dirname(petBoundsPath()), { recursive: true });
      fs.writeFileSync(petBoundsPath(), JSON.stringify({ ...petWindow.getBounds(), sitting }), 'utf8');
    } catch { /* keep moving even if saving the position fails */ }
  }, 250);
}

function createPetWindow() {
  const bounds = initialPetBounds();
  const workArea = screen.getDisplayMatching(bounds).workArea;

  petWindow = new BrowserWindow({
    ...bounds,
    frame: false,
    transparent: true,
    backgroundColor: '#00000000',
    alwaysOnTop: true,
    skipTaskbar: true,
    resizable: false,
    minWidth: Math.min(240, bounds.width),
    minHeight: Math.min(360, bounds.height),
    maxWidth: Math.min(900, workArea.width),
    maxHeight: Math.min(1200, workArea.height),
    movable: true,
    minimizable: false,
    maximizable: false,
    show: false,
    focusable: false,
    hasShadow: false,
    autoHideMenuBar: true,
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
    },
  });
  petWindow.setAlwaysOnTop(true, 'floating');
  petWindow.setIgnoreMouseEvents(true, { forward: true });
  petWindow.on('ready-to-show', () => petWindow.showInactive());
  petWindow.webContents.setWindowOpenHandler(() => ({ action: 'deny' }));
  petWindow.webContents.on('will-navigate', (event, url) => {
    if (!url.startsWith('http://127.0.0.1:8080/')) event.preventDefault();
  });
  petWindow.webContents.on('did-fail-load', (event, code, _description, url, isMainFrame) => {
    if (isMainFrame && url.startsWith('http://127.0.0.1:8080/') && code !== -3) {
      setTimeout(() => {
        if (!petWindow || petWindow.isDestroyed()) return;
        petWindow.showInactive();
        petWindow.loadURL(petPageUrl(true));
      }, 700);
    }
  });
  petWindow.webContents.on('render-process-gone', () => {
    setTimeout(() => {
      if (petWindow && !petWindow.isDestroyed()) {
        petWindow.showInactive();
        petWindow.loadURL(petPageUrl(true));
      }
    }, 800);
  });
  petWindow.webContents.on('did-finish-load', () => {
    petWindow.webContents.send('niko:interaction', interactive);
    petWindow.webContents.send('niko:sit', sitting);
  });
  petWindow.loadURL(petPageUrl());
  petWindow.on('move', () => {
    savePetBoundsSoon();
    if (!sitting) setSitting(true);
  });
  petWindow.on('resize', savePetBoundsSoon);
  petWindow.on('closed', () => { petWindow = null; });

  cursorTimer = setInterval(() => {
    if (!petWindow || petWindow.isDestroyed() || petWindow.webContents.isLoading()) return;
    const bounds = petWindow.getBounds();
    const point = screen.getCursorScreenPoint();
    petWindow.webContents.send('niko:cursor', {
      x: clamp((point.x - bounds.x) / bounds.width, 0, 1),
      y: clamp((point.y - bounds.y) / bounds.height, 0, 1),
    });
  }, 45);

  globalShortcut.register('CommandOrControl+Alt+Shift+I', () => setInteractive(!interactive));
  globalShortcut.register('CommandOrControl+Alt+Shift+M', () => {
    const enteringMoveMode = !interactive;
    setInteractive(enteringMoveMode);
    if (enteringMoveMode) setSitting(true);
  });
  globalShortcut.register('CommandOrControl+Alt+Shift+S', () => setSitting(!sitting));
  globalShortcut.register('CommandOrControl+Alt+Shift+H', () => {
    if (!petWindow || petWindow.isDestroyed()) return;
    if (petWindow.isVisible()) petWindow.hide();
    else petWindow.showInactive();
  });
  globalShortcut.register('CommandOrControl+Alt+Shift+R', recoverPet);
  globalShortcut.register('CommandOrControl+Alt+Shift+Q', () => app.quit());
  globalShortcut.register('CommandOrControl+Alt+Shift+C', () => {
    if (!chatWindow || chatWindow.isDestroyed()) return createChatWindow();
    if (chatWindow.isMinimized()) chatWindow.restore();
    else if (chatWindow.isVisible()) chatWindow.hide();
    else chatWindow.showInactive();
  });
  globalShortcut.register('CommandOrControl+Alt+Shift+V', toggleTalkFromShortcut);
}

function chatBoundsPath() {
  return path.join(app.getPath('userData'), 'niko-chat-window.json');
}

function initialChatBounds() {
  const displays = screen.getAllDisplays();
  try {
    const saved = JSON.parse(fs.readFileSync(chatBoundsPath(), 'utf8'));
    const display = displays.find(({ workArea }) =>
      saved.x < workArea.x + workArea.width && saved.x + saved.width > workArea.x
      && saved.y < workArea.y + workArea.height && saved.y + saved.height > workArea.y
    );
    if (display) {
      return {
        x: saved.x, y: saved.y,
        width: Math.max(360, Math.min(560, display.workArea.width, saved.width)),
        height: Math.max(320, Math.min(600, display.workArea.height, saved.height)),
      };
    }
  } catch { /* use the lower-left default on first run or after a screen change */ }
  const area = screen.getPrimaryDisplay().workArea;
  const width = Math.min(400, area.width);
  const height = Math.min(420, area.height);
  return { x: area.x + 18, y: area.y + area.height - height - 24, width, height };
}

function saveChatBoundsSoon() {
  clearTimeout(saveChatBoundsTimer);
  saveChatBoundsTimer = setTimeout(() => {
    if (!chatWindow || chatWindow.isDestroyed() || chatWindow.isMinimized()) return;
    try {
      fs.mkdirSync(path.dirname(chatBoundsPath()), { recursive: true });
      fs.writeFileSync(chatBoundsPath(), JSON.stringify(chatWindow.getBounds()), 'utf8');
    } catch { /* the companion still works if position saving is unavailable */ }
  }, 250);
}

function createChatWindow() {
  if (chatWindow && !chatWindow.isDestroyed()) {
    chatWindow.showInactive();
    return;
  }
  const bounds = initialChatBounds();
  chatWindow = new BrowserWindow({
    ...bounds,
    title: 'Niko Chat',
    frame: true,
    backgroundColor: '#211a2a',
    alwaysOnTop: true,
    skipTaskbar: true,
    resizable: true,
    minimizable: true,
    maximizable: false,
    minWidth: Math.min(360, bounds.width),
    minHeight: Math.min(320, bounds.height),
    show: false,
    autoHideMenuBar: true,
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
    },
  });
  chatWindow.setAlwaysOnTop(true, 'floating');
  chatWindow.webContents.setWindowOpenHandler(() => ({ action: 'deny' }));
  chatWindow.webContents.on('will-navigate', (event, url) => {
    if (!url.startsWith('http://127.0.0.1:8080/')) event.preventDefault();
  });
  chatWindow.once('ready-to-show', () => chatWindow && chatWindow.showInactive());
  chatWindow.on('move', saveChatBoundsSoon);
  chatWindow.on('resize', saveChatBoundsSoon);
  chatWindow.on('closed', () => { chatWindow = null; screenCaptureSourceId = null; });
  chatWindow.loadURL(`http://127.0.0.1:8080/chat.html?build=${rendererBuild}`);
}

function toggleTalkFromShortcut() {
  const needsCreate = !chatWindow || chatWindow.isDestroyed();
  if (needsCreate) createChatWindow();
  if (!chatWindow || chatWindow.isDestroyed()) return;
  if (chatWindow.isMinimized()) chatWindow.restore();
  chatWindow.show();
  chatWindow.focus();
  const sendShortcut = () => {
    if (chatWindow && !chatWindow.isDestroyed()) chatWindow.webContents.send('niko:talk-shortcut');
  };
  if (chatWindow.webContents.isLoading()) chatWindow.webContents.once('did-finish-load', sendShortcut);
  else sendShortcut();
}

app.whenReady().then(() => {
  session.defaultSession.setPermissionRequestHandler((webContents, permission, callback, details = {}) => {
    const isChatWindow = chatWindow && !chatWindow.isDestroyed() && webContents.id === chatWindow.webContents.id;
    const allowSelectedWindowCapture = permission === 'display-capture'
      && isChatWindow
      && Boolean(screenCaptureSourceId);
    const mediaTypes = Array.isArray(details.mediaTypes) ? details.mediaTypes : [];
    const allowMicrophone = permission === 'media'
      && isChatWindow
      && (!mediaTypes.length || mediaTypes.includes('audio'))
      && !mediaTypes.includes('video');
    callback(allowSelectedWindowCapture || allowMicrophone);
  });
  createPetWindow();
  createChatWindow();
  try { lastGoodnightDate = fs.readFileSync(goodnightStatePath(), 'utf8').trim(); } catch { /* first run */ }
  void refreshRoutinePreferences();
  setInterval(() => {
    void refreshRoutinePreferences();
    monitorDesktopRoutine();
  }, 15000);
});
app.on('before-quit', (event) => {
  if (finishingShutdown) return;
  event.preventDefault();
  net.fetch('http://127.0.0.1:8080/shutdown', { method: 'POST', body: '{}' })
    .catch(() => {})
    .finally(() => {
      finishingShutdown = true;
      app.quit();
    });
});
app.on('will-quit', () => {
  clearInterval(cursorTimer);
  clearTimeout(saveChatBoundsTimer);
  clearTimeout(savePetBoundsTimer);
  globalShortcut.unregisterAll();
});
