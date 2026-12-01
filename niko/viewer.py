"""Her body: a tiny web server for Niko's browser and desktop avatar pages.

Each page polls its own channel for poses and speech. When a voice clip is
waiting, the page plays it, moves her mouth to it, and calls /done afterward.

Browser clips stay queued until browser audio is enabled; desktop mode can use speakers as a fallback.
"""
import json
import os
import queue
import re
import subprocess
import sys
import threading
import time
import webbrowser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from collections import deque

import sounddevice as sd
import soundfile as sf

from niko import asr, llm, memory, preferences, wardrobe
from niko.config import ROOT

HOST, PORT = "127.0.0.1", 8080  # 127.0.0.1, not localhost: behaves the same on Windows and Linux

_clients = ("browser", "browser_companion", "desktop")
_voice_clips = {client: queue.Queue() for client in _clients}
_poses = {client: queue.Queue() for client in _clients}
_finished = {client: threading.Event() for client in _clients}
_speaker_playing = {client: threading.Event() for client in _clients}
_voice_stop_generation = {client: 0 for client in _clients}
_voice_ready = {client: threading.Event() for client in _clients}
_chat_messages = queue.Queue()  # messages entered in either chat page
_chat_replies = {client: queue.Queue() for client in _clients}
_chat_streams = {client: queue.Queue() for client in _clients}
_screen_watch_enabled = threading.Event()
_screen_watch_lock = threading.Lock()
_screen_watch_target = None
_screen_watch_generation = 0
_screen_watch_buffer = deque(maxlen=12)
_avatar_page_ready = {client: threading.Event() for client in _clients}
_page_last_seen = {client: float("-inf") for client in _clients}
_avatar = None                  # the .vrm file named in character_config.yaml
_avatar_version = 0
_config = None
_desktop_mode = False
_browser_companion = False
_output_client = "browser"


def _client(value=None):
    if value in _clients:
        return value
    if _desktop_mode:
        return "desktop"
    return "browser_companion" if _browser_companion else "browser"


class _Handler(SimpleHTTPRequestHandler):
    def do_GET(self):
        path = urlsplit(self.path).path
        query = parse_qs(urlsplit(self.path).query)
        client = _client((query.get("client") or [None])[0])
        if path == "/preferences":
            return self._send(json.dumps(preferences.read()).encode(), "application/json")
        if path == "/memory":
            return self._send(json.dumps({"notes": memory.list_notes(_config or {})}).encode(), "application/json")
        if path == "/approved-app":
            apps = preferences.read().get("approved_apps", [])
            return self._send(json.dumps({"apps": [{"alias": item["alias"]} for item in apps]}).encode(), "application/json")
        if path == "/approved-folder":
            folder = preferences.read().get("approved_folder")
            return self._send(json.dumps({"folder": folder}).encode(), "application/json")
        if path == "/history/search":
            term = " ".join((query.get("q") or [""])[0].split())[:120]
            if len(term) < 2:
                return self._send(b'{"results":[]}', "application/json")
            try:
                history_path = ROOT / (_config or {}).get("history_file", "chat_history.json")
                history = json.loads(history_path.read_text(encoding="utf-8")) if history_path.exists() else []
                if not isinstance(history, list):
                    history = []
            except (OSError, ValueError, TypeError):
                history = []
            results = []
            needle = term.casefold()
            for index in range(len(history) - 1, -1, -1):
                item = history[index]
                if not isinstance(item, dict) or item.get("role") not in {"user", "assistant"}:
                    continue
                content = llm.normalize_visible_text(str(item.get("content", "")))
                location = content.casefold().find(needle)
                if location < 0:
                    continue
                start = max(0, location - 180)
                end = min(len(content), location + len(term) + 420)
                results.append({"index": index, "role": item["role"], "content": content[start:end]})
                if len(results) >= 30:
                    break
            return self._send(json.dumps({"results": results}, ensure_ascii=False).encode(), "application/json")
        if path == "/wardrobe":
            selected = _avatar.name if _avatar else None
            return self._send(json.dumps({
                "models": wardrobe.models(_config), "selected": selected, "version": _avatar_version,
            }).encode(), "application/json")
        if path == "/avatar.vrm":
            return self._send(_avatar.read_bytes(), "application/octet-stream")
        if path == "/chat/reply":
            deltas = []
            reset = False
            while True:
                try:
                    fragment = _chat_streams[client].get_nowait()
                except queue.Empty:
                    break
                if fragment is None:
                    deltas.clear()
                    reset = True
                else:
                    deltas.append(fragment)
            try:
                reply = _chat_replies[client].get_nowait()
            except queue.Empty:
                reply = None
            return self._send(json.dumps({"text": reply, "delta": "".join(deltas), "reset": reset}, ensure_ascii=False).encode(), "application/json")
        if path == "/screen-watch":
            with _screen_watch_lock:
                target = _screen_watch_target
                observations = len(_screen_watch_buffer)
            payload = {
                "enabled": _screen_watch_enabled.is_set(),
                "sourceId": target["sourceId"] if target else None,
                "title": target["title"] if target else None,
                "generation": _screen_watch_generation,
                "observations": observations,
            }
            return self._send(json.dumps(payload).encode(), "application/json")
        if path != "/next":
            return super().do_GET()  # the page and the voice clip, from client/
        _page_last_seen[client] = time.monotonic()
        _avatar_page_ready[client].set()
        if client == "desktop":
            _voice_ready[client].set()
        try:
            pose = _poses[client].get_nowait()
        except queue.Empty:
            pose = None
        if pose is not None:
            payload = {"pose": pose}
        elif _voice_ready[client].is_set():
            try:
                payload = _voice_clips[client].get_nowait()
            except queue.Empty:
                payload = {}
            if not isinstance(payload, dict):
                payload = {"audio": payload}
        else:
            payload = {}
        payload["avatarVersion"] = _avatar_version
        payload["voiceStopGeneration"] = _voice_stop_generation[client]
        self._send(json.dumps(payload).encode(), "application/json")

    def do_POST(self):
        global _avatar, _avatar_version
        path = urlsplit(self.path).path
        query = parse_qs(urlsplit(self.path).query)
        client = _client((query.get("client") or [None])[0])
        if path == "/done":
            _finished[client].set()
        elif path == "/voice-ready":
            _voice_ready[client].set()
            return self._send(b'{"ready":true}', "application/json")
        elif path == "/stop-speaking":
            stop_speaking(client)
            return self._send(b'{"stopped":true}', "application/json")
        elif path == "/wardrobe/import":
            filename = (query.get("filename") or [""])[0]
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except (TypeError, ValueError):
                self.close_connection = True
                return self._send(b'{"error":"Invalid file size"}', "application/json", 400)
            if not wardrobe.safe_filename(filename):
                self.close_connection = True
                return self._send(b'{"error":"Use a simple .vrm filename without folders"}', "application/json", 400)
            if length < 12 or length > 200 * 1024 * 1024:
                self.close_connection = True
                return self._send(b'{"error":"Choose a VRM file smaller than 200 MB"}', "application/json", 413)
            destination = wardrobe.MODEL_DIRECTORY / filename
            if destination.exists():
                self.close_connection = True
                return self._send(b'{"error":"That filename is already in the wardrobe. Rename the new file and try again"}', "application/json", 409)
            wardrobe.MODEL_DIRECTORY.mkdir(parents=True, exist_ok=True)
            temporary = wardrobe.MODEL_DIRECTORY / f".niko-import-{threading.get_ident()}-{time.time_ns()}.partial"
            written = 0
            try:
                first = self.rfile.read(12)
                if len(first) != 12 or first[:4] != b"glTF" or int.from_bytes(first[4:8], "little") != 2 \
                        or int.from_bytes(first[8:12], "little") != length:
                    self.close_connection = True
                    return self._send(b'{"error":"That file is not a valid binary VRM model"}', "application/json", 415)
                with temporary.open("xb") as output:
                    output.write(first)
                    written = len(first)
                    while written < length:
                        chunk = self.rfile.read(min(1024 * 1024, length - written))
                        if not chunk:
                            raise OSError("The upload ended before the full model arrived")
                        output.write(chunk)
                        written += len(chunk)
                if destination.exists():
                    raise FileExistsError("That filename is already in the wardrobe")
                os.rename(temporary, destination)
            except FileExistsError as exc:
                temporary.unlink(missing_ok=True)
                return self._send(json.dumps({"error": str(exc)}).encode(), "application/json", 409)
            except OSError as exc:
                temporary.unlink(missing_ok=True)
                return self._send(json.dumps({"error": str(exc)}).encode(), "application/json", 400)
            return self._send(json.dumps({
                "imported": filename, "models": wardrobe.models(_config),
                "selected": _avatar.name if _avatar else None,
            }).encode(), "application/json")
        elif path == "/transcribe":
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except (TypeError, ValueError):
                return self._send(b'{"error":"Invalid audio length"}', "application/json", 400)
            if length <= 0 or length > 24 * 1024 * 1024:
                return self._send(b'{"error":"Audio is empty or too large"}', "application/json", 413)
            if not self.headers.get("Content-Type", "").lower().startswith("audio/"):
                return self._send(b'{"error":"Send a microphone audio recording"}', "application/json", 415)
            audio = self.rfile.read(length)
            if len(audio) != length:
                return self._send(b'{"error":"Audio upload was incomplete"}', "application/json", 400)
            stop_speaking(client)
            _chat_messages.put({"type": "voice-input", "audio": audio, "client": client})
            return self._send(b'{"accepted":true}', "application/json", 202)
        elif path in {"/chat", "/pose", "/interaction", "/open-folder", "/shutdown", "/screen-watch", "/screen-observation", "/preferences", "/memory", "/desktop-event", "/wardrobe", "/approved-app", "/wake-word", "/approved-folder", "/clipboard", "/folder-assist", "/notification-brief", "/screen-question", "/stop-speaking", "/media-control"}:
            try:
                length = int(self.headers.get("Content-Length", "0"))
                limit = 10000 if path == "/screen-observation" else 24000 if path == "/chat" else 4096
                if length < 0 or length > limit:
                    return self._send(b'{"error":"Request is too large"}', "application/json", 413)
                payload = json.loads(self.rfile.read(length).decode("utf-8")) if length else {}
            except (ValueError, UnicodeDecodeError):
                return self._send(b'{"error":"Invalid request"}', "application/json", 400)
            client = _client(payload.get("client", client))
            if path == "/shutdown":
                _chat_messages.put(None)
            elif path == "/wake-word":
                enabled = payload.get("enabled")
                hands_free = payload.get("handsFreeFollowups", preferences.read().get("hands_free_followups", False))
                if not isinstance(enabled, bool) or not isinstance(hands_free, bool):
                    return self._send(b'{"error":"Choose valid wake word settings"}', "application/json", 400)
                updated = preferences.update({"wake_word_enabled": enabled, "hands_free_followups": hands_free})
                _chat_messages.put({"type": "wake-word-setting", "enabled": enabled,
                                    "handsFreeFollowups": hands_free, "client": client})
                return self._send(json.dumps({
                    "enabled": updated["wake_word_enabled"],
                    "handsFreeFollowups": updated["hands_free_followups"],
                }).encode(), "application/json")
            elif path == "/approved-folder":
                action = payload.get("action")
                if action == "clear":
                    updated = preferences.update({"approved_folder": None})
                    return self._send(json.dumps({"folder": updated["approved_folder"]}).encode(), "application/json")
                if action != "select":
                    return self._send(b'{"error":"Choose a folder or clear the selection"}', "application/json", 400)
                try:
                    from niko.local_files import approve_folder
                    folder = str(approve_folder(payload.get("path", "")))
                except (OSError, RuntimeError, ValueError) as exc:
                    return self._send(json.dumps({"error": str(exc) or "Choose an existing folder on this PC."}).encode(), "application/json", 400)
                updated = preferences.update({"approved_folder": folder})
                return self._send(json.dumps({"folder": updated["approved_folder"]}).encode(), "application/json")
            elif path == "/clipboard":
                _chat_messages.put({"type": "clipboard-request", "client": client})
                return self._send(b'{"accepted":true}', "application/json", 202)
            elif path == "/media-control":
                if not preferences.read().get("media_controls_enabled", True):
                    return self._send(b'{"error":"Turn on media controls in Extras first"}', "application/json", 403)
                action = payload.get("action")
                if action not in {"play_pause", "next", "previous", "volume_up", "volume_down", "volume_mute"}:
                    return self._send(b'{"error":"Choose a media or volume control"}', "application/json", 400)
                _chat_messages.put({"type": "media-control", "action": action, "client": client})
                return self._send(b'{"accepted":true}', "application/json", 202)
            elif path == "/folder-assist":
                folder = preferences.read().get("approved_folder")
                if not folder:
                    return self._send(b'{"error":"Choose one folder in Extras first"}', "application/json", 400)
                action = payload.get("action")
                query_text = " ".join(str(payload.get("query", "")).split())[:300]
                if action not in {"search", "summarize"}:
                    return self._send(b'{"error":"Choose search or summarize"}', "application/json", 400)
                if action == "search" and len(query_text) < 2:
                    return self._send(b'{"error":"Type at least two characters to search"}', "application/json", 400)
                _chat_messages.put({"type": "folder-assist", "action": action,
                                    "query": query_text, "folder": folder, "client": client})
                return self._send(b'{"accepted":true}', "application/json", 202)
            elif path == "/notification-brief":
                with _screen_watch_lock:
                    target = dict(_screen_watch_target) if _screen_watch_target else None
                    observations = list(_screen_watch_buffer)
                if not _screen_watch_enabled.is_set() or not target or not observations:
                    return self._send(b'{"error":"Turn on Watch for an app first and wait for it to read visible text"}', "application/json", 400)
                _chat_messages.put({"type": "notification-brief", "title": target["title"],
                                    "observations": observations, "client": client})
                return self._send(b'{"accepted":true}', "application/json", 202)
            elif path == "/screen-question":
                with _screen_watch_lock:
                    target = dict(_screen_watch_target) if _screen_watch_target else None
                    observations = list(_screen_watch_buffer)
                question = " ".join(str(payload.get("question", "")).split())[:600]
                if not _screen_watch_enabled.is_set() or not target or not observations:
                    return self._send(b'{"error":"Turn on Watch for an app and wait for Niko to read some text first"}', "application/json", 400)
                if len(question) < 2:
                    return self._send(b'{"error":"Type what you want to ask about the watched window"}', "application/json", 400)
                _chat_messages.put({"type": "screen-question", "title": target["title"],
                                    "observations": observations, "question": question, "client": client})
                return self._send(b'{"accepted":true}', "application/json", 202)
            elif path == "/approved-app":
                action = payload.get("action")
                apps = list(preferences.read().get("approved_apps", []))
                if action == "remove":
                    alias = str(payload.get("alias", "")).strip().casefold()
                    apps = [item for item in apps if item["alias"].casefold() != alias]
                elif action == "add":
                    alias = re.sub(r"\s+", " ", str(payload.get("alias", "")).strip())
                    raw_path = str(payload.get("path", "")).strip().strip('"')
                    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 _-]{0,31}", alias):
                        return self._send(b'{"error":"Use a short app name made of letters, numbers, spaces, _ or -"}', "application/json", 400)
                    if alias.casefold() in {"calculator", "calc", "notepad", "browser", "niko", "volume up", "volume down", "volume mute"}:
                        return self._send(b'{"error":"That name is already reserved for a built-in command"}', "application/json", 400)
                    if any(item["alias"].casefold() == alias.casefold() for item in apps):
                        return self._send(b'{"error":"That app name is already saved"}', "application/json", 409)
                    if len(apps) >= 24:
                        return self._send(b'{"error":"Remove an app before adding another; the list is full"}', "application/json", 400)
                    try:
                        app_path = Path(raw_path)
                        if not app_path.is_absolute() or app_path.suffix.casefold() != ".exe" or app_path.is_symlink():
                            raise ValueError
                        app_path = app_path.resolve(strict=True)
                        if not app_path.is_file():
                            raise ValueError
                    except (OSError, RuntimeError, ValueError):
                        return self._send(b'{"error":"Choose an existing .exe file on this PC"}', "application/json", 400)
                    apps.append({"alias": alias, "path": str(app_path)})
                else:
                    return self._send(b'{"error":"Choose add or remove"}', "application/json", 400)
                updated = preferences.update({"approved_apps": apps})
                return self._send(json.dumps({"apps": [{"alias": item["alias"]} for item in updated["approved_apps"]]}).encode(), "application/json")
            elif path == "/preferences":
                updated = preferences.update(payload)
                return self._send(json.dumps(updated).encode(), "application/json")
            elif path == "/wardrobe":
                filename = payload.get("filename")
                selected = wardrobe.resolve(filename, _config)
                if selected is None:
                    return self._send(b'{"error":"Choose a VRM model from the local wardrobe"}', "application/json", 400)
                if _avatar and _avatar.resolve() == selected.resolve():
                    return self._send(json.dumps({
                        "selected": selected.name, "version": _avatar_version, "unchanged": True,
                    }).encode(), "application/json")
                preferences.update({"avatar_model": selected.name})
                _avatar = selected
                _avatar_version += 1
                return self._send(json.dumps({
                    "selected": selected.name, "version": _avatar_version,
                }).encode(), "application/json")
            elif path == "/memory":
                action = payload.get("action")
                if action == "add":
                    note = str(payload.get("note", "")).strip()
                    if len(note) > memory.MAX_NOTE_CHARS:
                        return self._send(b'{"error":"Keep each note under 240 characters"}', "application/json", 400)
                    memory.add(_config or {}, note)
                elif action == "edit":
                    note = str(payload.get("note", "")).strip()
                    if len(note) > memory.MAX_NOTE_CHARS:
                        return self._send(b'{"error":"Keep each note under 240 characters"}', "application/json", 400)
                    if not memory.edit(_config or {}, payload.get("index"), note):
                        return self._send(b'{"error":"That memory note could not be edited"}', "application/json", 400)
                elif action == "remove":
                    if not memory.remove(_config or {}, payload.get("index")):
                        return self._send(b'{"error":"That memory note was not found"}', "application/json", 404)
                elif action == "clear":
                    memory.clear(_config or {})
                else:
                    return self._send(b'{"error":"Choose add, remove, or clear"}', "application/json", 400)
                return self._send(json.dumps({"notes": memory.list_notes(_config or {})}).encode(), "application/json")
            elif path == "/desktop-event":
                event_type = payload.get("event")
                if event_type not in {"returned", "stretch", "goodnight", "focus-complete", "break-complete"}:
                    return self._send(b'{"error":"Unknown desktop event"}', "application/json", 400)
                try:
                    away_seconds = max(0, min(86400, int(payload.get("awaySeconds", 0))))
                except (TypeError, ValueError):
                    away_seconds = 0
                try:
                    break_minutes = max(1, min(60, int(payload.get("breakMinutes", 5))))
                except (TypeError, ValueError):
                    break_minutes = 5
                _chat_messages.put({"type": "desktop-event", "event": event_type,
                                    "awaySeconds": away_seconds, "breakMinutes": break_minutes, "client": client})
                return self._send(b'{"accepted":true}', "application/json", 202)
            elif path == "/pose":
                animation_id = str(payload.get("id", "")).strip()
                manifest_path = ROOT / "client" / "animations" / "manifest.json"
                try:
                    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                    allowed_ids = {
                        str(item.get("id", ""))
                        for item in manifest.get("animations", [])
                        if isinstance(item, dict)
                    }
                except (OSError, json.JSONDecodeError, AttributeError):
                    return self._send(b'{"error":"Animation list is unavailable"}', "application/json", 503)
                if animation_id not in allowed_ids:
                    return self._send(b'{"error":"Choose an animation from the list"}', "application/json", 400)
                _poses[client].put(animation_id)
                return self._send(b'{"queued":true}', "application/json", 202)
            elif path == "/open-folder":
                _chat_messages.put({"type": "open-folder", "client": client})
            elif path == "/interaction":
                zone = str(payload.get("zone", ""))
                if zone not in {"head", "body", "lower"}:
                    return self._send(b'{"error":"Unknown interaction"}', "application/json", 400)
                _chat_messages.put({"type": "interaction", "zone": zone, "client": client})
            elif path == "/screen-watch":
                enabled = payload.get("enabled")
                if not isinstance(enabled, bool):
                    return self._send(b'{"error":"Choose whether screen watch is on"}', "application/json", 400)
                if enabled:
                    source_id = str(payload.get("sourceId", ""))[:160]
                    title = str(payload.get("title", "")).strip()[:240]
                    if not re.fullmatch(r"window:[^:]+:[^:]+", source_id) or not title:
                        return self._send(b'{"error":"Choose an application window first"}', "application/json", 400)
                    set_screen_watch(True, {"sourceId": source_id, "title": title})
                else:
                    set_screen_watch(False)
                return self._send(json.dumps({
                    "enabled": _screen_watch_enabled.is_set(), "generation": _screen_watch_generation,
                }).encode(), "application/json")
            elif path == "/screen-observation":
                with _screen_watch_lock:
                    target = dict(_screen_watch_target) if _screen_watch_target else None
                source_id = str(payload.get("sourceId", ""))
                try:
                    generation = int(payload.get("generation", -1))
                except (TypeError, ValueError):
                    generation = -1
                text = str(payload.get("text", "")).strip()[:6000]
                brief_only = payload.get("briefOnly", False) is True
                if (not _screen_watch_enabled.is_set() or not target
                        or source_id != target.get("sourceId") or generation != _screen_watch_generation):
                    return self._send(b'{"error":"Screen watch has changed"}', "application/json", 409)
                if len(text) < 48:
                    return self._send(b'{"error":"No readable text was found"}', "application/json", 400)
                with _screen_watch_lock:
                    if not _screen_watch_buffer or _screen_watch_buffer[-1]["text"] != text:
                        _screen_watch_buffer.append({
                            "text": text,
                            "time": time.strftime("%H:%M"),
                        })
                if brief_only:
                    return self._send(b'{"accepted":true}', "application/json")
                _chat_messages.put({
                    "type": "screen-observation", "title": target["title"], "text": text,
                    "sourceId": source_id, "generation": generation, "client": client,
                })
                return self._send(b'{"accepted":true}', "application/json")
            else:
                message = str(payload.get("text", "")).strip()
                if not message:
                    return self._send(b'{"error":"Message is empty"}', "application/json", 400)
                stop_speaking(client)
                _chat_messages.put({"type": "chat", "text": message[:14000], "client": client})
        self._send(b"{}", "application/json")

    def _send(self, body, content_type, status=200):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass  # keep the terminal readable


def start(cfg, open_browser=True, companion=False):
    global _avatar, _avatar_version, _config, _desktop_mode, _browser_companion, _output_client
    _desktop_mode = not open_browser
    _browser_companion = bool(open_browser and companion)
    _output_client = "desktop" if _desktop_mode else ("browser_companion" if companion else "browser")
    _config = cfg
    for client in _clients:
        _avatar_page_ready[client].clear()
        _voice_ready[client].clear()
        _page_last_seen[client] = float("-inf")
    saved_model = preferences.read().get("avatar_model")
    _avatar = wardrobe.resolve(saved_model, cfg) if saved_model else None
    if _avatar is None:
        _avatar = ROOT / cfg["vrm_model"]
    _avatar_version = 0
    if not _avatar.exists():
        sys.exit(f"[setup] Avatar not found: {_avatar}. Check vrm_model in character_config.yaml.")
    try:
        server = ThreadingHTTPServer((HOST, PORT), partial(_Handler, directory=str(ROOT / "client")))
    except OSError:
        sys.exit(f"[setup] Port {PORT} is busy (is Niko already running?). Close it or change PORT in niko/viewer.py.")
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(f"[viewer] avatar: {cfg['vrm_model']}")
    if open_browser:
        page = "/companion.html" if companion else "/"
        print(f"[viewer] browser page: http://{HOST}:{PORT}{page}  (click the avatar once to enable voice)")
        try:
            webbrowser.open(f"http://{HOST}:{PORT}{page}", new=2)
        except Exception:
            pass
    else:
        print(f"[viewer] desktop avatar page: http://{HOST}:{PORT}?desktop=1")


def start_desktop_overlay():
    """Launch the transparent Electron desktop window that hosts the existing avatar page."""
    app_dir = ROOT / "desktop"
    electron = app_dir / "node_modules" / "electron" / "dist" / "electron.exe"
    if not electron.exists():
        sys.exit("[desktop] Desktop runtime is not installed yet. Run Setup Niko Desktop.bat once, then retry.")
    try:
        subprocess.Popen(
            [str(electron), str(app_dir)],
            cwd=app_dir,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except OSError as exc:
        sys.exit(f"[desktop] Could not start the Niko desktop window: {exc}")


def wait_for_chat_message(timeout=None):
    """Wait for a chat/control message; None means the app is closing."""
    try:
        return _chat_messages.get(timeout=timeout)
    except queue.Empty:
        return {"type": "idle"}


def publish_chat_reply(text):
    """Show Niko's latest reply in the chat page handling the current turn."""
    _chat_replies[_output_client].put(str(text))


def publish_chat_token(fragment):
    """Stream one generated text fragment to the chat page for the current turn."""
    _chat_streams[_output_client].put(fragment)


def publish_wake_word(kind, text="", client=None):
    """Route local wake-word recognition through the normal chat loop."""
    _chat_messages.put({"type": "wake-word", "event": kind, "text": str(text)[:1000], "client": _client(client)})


def set_output_client(client):
    """Route this chat turn's voice, gestures, and reply text to its own avatar page."""
    global _output_client
    _output_client = _client(client)


def stop_speaking(client=None):
    """Stop the current voice and discard queued speech for one avatar page."""
    target = _client(client or _output_client)
    while True:
        try:
            _voice_clips[target].get_nowait()
        except queue.Empty:
            break
    _voice_stop_generation[target] += 1
    _finished[target].set()
    asr.resume_wake_listener()
    if _speaker_playing[target].is_set():
        try:
            sd.stop()
        except Exception:
            pass


def screen_watch_enabled():
    return _screen_watch_enabled.is_set()


def set_screen_watch(enabled, target=None):
    global _screen_watch_target, _screen_watch_generation
    _screen_watch_generation += 1
    if enabled and target:
        with _screen_watch_lock:
            _screen_watch_target = dict(target)
            _screen_watch_buffer.clear()
        _screen_watch_enabled.set()
    else:
        _screen_watch_enabled.clear()
        with _screen_watch_lock:
            _screen_watch_target = None
            _screen_watch_buffer.clear()


def screen_watch_target():
    with _screen_watch_lock:
        return dict(_screen_watch_target) if _screen_watch_target else None


def screen_watch_generation():
    return _screen_watch_generation


def screen_watch_observations():
    """Return the small in-memory OCR buffer for the currently selected window."""
    with _screen_watch_lock:
        return list(_screen_watch_buffer)


def play(wav_path, emotion="relaxed", gesture=None, speech_pose=None):
    """Play her voice on the avatar page, or the speakers if no page is open. Returns when she is done."""
    duration = sf.info(wav_path).duration
    client = _output_client
    if client == "desktop" and not _avatar_page_ready[client].is_set():
        _avatar_page_ready[client].wait(timeout=30)
    if client == "browser" or (
        client == "browser_companion" or
        _avatar_page_ready[client].is_set() and time.monotonic() - _page_last_seen[client] < 2
    ):
        print("[viewer] lip-syncing Fish audio in the avatar page")
        _finished[client].clear()
        payload = {
            "audio": f"audio/{wav_path.name}?v={time.time()}",  # ?v= prevents replaying the previous clip
            "emotion": emotion,
        }
        if gesture:
            payload["gesture"] = gesture
        if speech_pose:
            payload["speechPose"] = speech_pose
        _voice_clips[client].put(payload)
        if client in {"browser", "browser_companion"} and not _voice_ready[client].is_set():
            print("[viewer] voice is queued for the browser page until its audio is enabled")
            return
        if not _finished[client].wait(timeout=duration + 10):
            print("[viewer] the page never said the clip ended; carrying on")
    else:
        print("[viewer] avatar page is not active; playing on speakers without lip-sync. Open it and click once first.")
        data, sample_rate = sf.read(wav_path)
        _speaker_playing[client].set()
        try:
            sd.play(data, sample_rate)
            sd.wait()
        finally:
            _speaker_playing[client].clear()


def speak_text(text, cfg=None, emotion="relaxed", gesture=None, speech_pose=None):
    """Queue text for the avatar page's built-in browser voice."""
    profile = (cfg or {}).get("browser_tts", {})
    pitch_shift, pace = {
        "happy": (1.04, 1.03), "surprised": (1.06, 1.04),
        "sad": (0.96, 0.94), "angry": (0.98, 0.98),
    }.get(emotion, (1.0, 1.0))
    payload = {
        "text": text,
        "emotion": emotion,
        "pitch": min(2.0, profile.get("pitch", 1.26) * pitch_shift),
        "rate": min(2.0, profile.get("rate", 1.02) * pace),
        "voice_contains": profile.get("voice_contains", "Zira"),
    }
    if gesture:
        payload["gesture"] = gesture
    if speech_pose:
        payload["speechPose"] = speech_pose
    _voice_clips[_output_client].put(payload)


def queue_pose(pose, client=None):
    """Ask the open avatar page to play one named procedural pose or VRMA clip."""
    target = _client(client or _output_client)
    _poses[target].put(str(pose))
    if time.monotonic() - _page_last_seen[target] >= 2:
        print(f"[viewer] Motion queued for the {target} avatar page.")
