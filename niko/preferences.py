"""Local settings for Niko's optional companion features."""
import json
import os
import re
import threading
from pathlib import Path
from niko.config import ROOT

_PATH = ROOT / "niko_preferences.json"
MOODS = {"sassy", "sweet", "sleepy", "focused", "chaotic"}
ACTIVITY_MODES = {"study", "game", "chill"}
DESKTOP_COMMANDS = {
    "open_calculator", "open_notepad", "open_browser",
    "volume_up", "volume_down", "volume_mute",
}
SCENE_THEMES = {"moonlit", "sakura", "ocean", "sunset", "cyber"}
SCENE_LIGHTING = {"soft", "warm", "cool"}
DEFAULTS = {
    "mood": "sassy",
    "greet_on_start": True,
    "return_greeting": True,
    "stretch_breaks": False,
    "stretch_interval_minutes": 45,
    "goodnight_enabled": False,
    "goodnight_time": "22:00",
    "idle_animations": True,
    "avatar_model": None,
    "activity_mode": "chill",
    "sass_level": 65,
    "chatty_level": 45,
    "helpfulness_level": 80,
    "avoid_topics": "",
    "desktop_commands": [],
    "media_controls_enabled": True,
    "approved_apps": [],
    "approved_folder": None,
    "wake_word_enabled": False,
    "hands_free_followups": False,
    "scene_theme": "moonlit",
    "scene_lighting": "soft",
}
MOOD_INSTRUCTIONS = {
    "sassy": "Keep Niko's usual teasing, witty, slightly rude personality. Be helpful underneath the sass.",
    "sweet": "Niko is warm and affectionate, with gentle humor. Stay concise and don't become overly flattering.",
    "sleepy": "Niko is drowsy and unhurried, with dry sleepy humor. Keep important explanations clear.",
    "focused": "Niko is direct, observant, and especially clear. Keep jokes brief and prioritize useful answers.",
    "chaotic": "Niko is playful and unpredictable, with quick jokes and energetic phrasing. Keep facts and instructions accurate.",
}
_write_lock = threading.Lock()


def _clean(raw):
    value = dict(DEFAULTS)
    if not isinstance(raw, dict):
        return value
    if isinstance(raw.get("mood"), str) and raw["mood"] in MOODS:
        value["mood"] = raw["mood"]
    if isinstance(raw.get("activity_mode"), str) and raw["activity_mode"] in ACTIVITY_MODES:
        value["activity_mode"] = raw["activity_mode"]
    if isinstance(raw.get("scene_theme"), str) and raw["scene_theme"] in SCENE_THEMES:
        value["scene_theme"] = raw["scene_theme"]
    if isinstance(raw.get("scene_lighting"), str) and raw["scene_lighting"] in SCENE_LIGHTING:
        value["scene_lighting"] = raw["scene_lighting"]
    for key in ("greet_on_start", "return_greeting", "stretch_breaks", "idle_animations", "media_controls_enabled"):
        if isinstance(raw.get(key), bool):
            value[key] = raw[key]
    if isinstance(raw.get("goodnight_enabled"), bool):
        value["goodnight_enabled"] = raw["goodnight_enabled"]
    avatar_model = raw.get("avatar_model")
    if isinstance(avatar_model, str) and avatar_model.lower().endswith(".vrm") \
            and len(avatar_model) <= 120 and not any(char in avatar_model for char in "/\\:"):
        value["avatar_model"] = avatar_model
    for key in ("sass_level", "chatty_level", "helpfulness_level"):
        level = raw.get(key)
        if isinstance(level, int) and not isinstance(level, bool):
            value[key] = max(0, min(100, level))
    avoid_topics = raw.get("avoid_topics")
    if isinstance(avoid_topics, str):
        value["avoid_topics"] = " ".join(avoid_topics.split())[:400]
    desktop_commands = raw.get("desktop_commands")
    if isinstance(desktop_commands, list):
        value["desktop_commands"] = sorted({item for item in desktop_commands if isinstance(item, str) and item in DESKTOP_COMMANDS})
    if isinstance(raw.get("wake_word_enabled"), bool):
        value["wake_word_enabled"] = raw["wake_word_enabled"]
    if isinstance(raw.get("hands_free_followups"), bool):
        value["hands_free_followups"] = raw["hands_free_followups"]
    raw_folder = raw.get("approved_folder")
    if isinstance(raw_folder, str) and len(raw_folder) <= 520:
        try:
            folder = Path(raw_folder)
            if folder.is_absolute() and not folder.is_symlink():
                folder = folder.resolve(strict=True)
                if folder.is_dir():
                    value["approved_folder"] = str(folder)
        except (OSError, RuntimeError, ValueError):
            pass
    approved_apps = raw.get("approved_apps")
    if isinstance(approved_apps, list):
        cleaned_apps = []
        seen_aliases = set()
        for item in approved_apps[:24]:
            if not isinstance(item, dict):
                continue
            alias = item.get("alias")
            raw_path = item.get("path")
            if not isinstance(alias, str) or not isinstance(raw_path, str) or len(raw_path) > 520:
                continue
            alias = re.sub(r"\s+", " ", alias.strip())
            normalized_alias = alias.casefold()
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 _-]{0,31}", alias) or normalized_alias in seen_aliases:
                continue
            if normalized_alias in {"calculator", "calc", "notepad", "browser", "niko", "volume up", "volume down", "volume mute"}:
                continue
            try:
                app_path = Path(raw_path)
                if not app_path.is_absolute() or app_path.suffix.casefold() != ".exe" or app_path.is_symlink():
                    continue
                resolved = app_path.resolve(strict=True)
                if not resolved.is_file():
                    continue
            except (OSError, RuntimeError, ValueError):
                continue
            cleaned_apps.append({"alias": alias, "path": str(resolved)})
            seen_aliases.add(normalized_alias)
        value["approved_apps"] = cleaned_apps
    goodnight_time = raw.get("goodnight_time")
    if isinstance(goodnight_time, str) and len(goodnight_time) == 5 and goodnight_time[2] == ":" \
            and goodnight_time[:2].isdigit() and goodnight_time[3:].isdigit() \
            and 0 <= int(goodnight_time[:2]) <= 23 and 0 <= int(goodnight_time[3:]) <= 59:
        value["goodnight_time"] = goodnight_time
    interval = raw.get("stretch_interval_minutes")
    if isinstance(interval, int) and interval in {30, 45, 60}:
        value["stretch_interval_minutes"] = interval
    return value


def read():
    try:
        return _clean(json.loads(_PATH.read_text(encoding="utf-8")))
    except (OSError, ValueError, TypeError):
        return dict(DEFAULTS)


def update(changes):
    with _write_lock:
        current = read()
        if not isinstance(changes, dict):
            return current
        merged = dict(current)
        for key in DEFAULTS:
            if key in changes:
                merged[key] = changes[key]
        cleaned = _clean(merged)
        temporary = _PATH.with_name(f"{_PATH.stem}.{threading.get_ident()}.tmp")
        temporary.write_text(json.dumps(cleaned, indent=2), encoding="utf-8")
        os.replace(temporary, _PATH)
        return cleaned


def mood_instruction(mood=None):
    selected = mood if mood in MOODS else DEFAULTS["mood"]
    return MOOD_INSTRUCTIONS[selected]


def reply_instruction(settings=None):
    """Combine the selected activity and personality controls into concise reply guidance."""
    settings = _clean(settings if isinstance(settings, dict) else read())
    modes = {
        "study": "The user is in Study mode. Stay on task, explain clearly, keep banter brief, and encourage progress without nagging.",
        "game": "The user is in Game mode. Be energetic and playful, react to wins and losses, and keep instructions easy to follow.",
        "chill": "The user is in Chill mode. Keep the conversation relaxed, casual, and unhurried.",
    }
    sass = settings["sass_level"]
    chatty = settings["chatty_level"]
    helpfulness = settings["helpfulness_level"]
    sass_text = "gentle and sweet" if sass < 25 else "mildly teasing" if sass < 50 else "witty and noticeably sassy" if sass < 80 else "sharply teasing but never cruel"
    chatty_text = "very concise" if chatty < 25 else "brief" if chatty < 50 else "conversational" if chatty < 80 else "quite chatty, while staying relevant"
    detail_text = "give the essentials" if helpfulness < 35 else "give practical help" if helpfulness < 70 else "give useful detail and clear steps when needed"
    instructions = [
        mood_instruction(settings["mood"]), modes[settings["activity_mode"]],
        f"Personality controls: teasing level {sass_text}; chat level {chatty_text}; helpfulness {detail_text}. Keep every answer accurate and respectful.",
    ]
    if settings["avoid_topics"]:
        instructions.append(
            "The user asked you to avoid these subjects or behaviors unless they bring them up: "
            + settings["avoid_topics"] + "."
        )
    return " ".join(instructions)
