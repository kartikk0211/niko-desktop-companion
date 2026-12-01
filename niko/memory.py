"""Small persistent memory notes for Niko."""
import re

from niko.config import ROOT

MAX_NOTE_CHARS = 240
MAX_MEMORY_CHARS = 2000


def _path(cfg):
    return ROOT / cfg.get("memory_file", "niko_memory.txt")


def read(cfg):
    path = _path(cfg)
    return path.read_text(encoding="utf-8").strip() if path.exists() else ""


def list_notes(cfg):
    text = read(cfg)
    return [line[2:].strip() if line.startswith("- ") else line.strip()
            for line in text.splitlines() if line.strip()]


def add(cfg, note):
    note = " ".join(note.split()).strip(" .")[:MAX_NOTE_CHARS]
    if not note:
        return False

    path = _path(cfg)
    entries = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    line = f"- {note}"
    if any(entry.casefold() == line.casefold() for entry in entries):
        return False

    # A changed name or preferred form of address replaces the older fact.
    if note.casefold().startswith("the user's name is "):
        entries = [entry for entry in entries if not entry.casefold().startswith("- the user's name is ")]

    entries.append(line)
    while entries and len("\n".join(entries)) > MAX_MEMORY_CHARS:
        entries.pop(0)
    path.write_text("\n".join(entries) + "\n", encoding="utf-8")
    return True


def clear(cfg):
    path = _path(cfg)
    if path.exists():
        path.unlink()


def remove(cfg, index):
    entries = list_notes(cfg)
    if not isinstance(index, int) or index < 0 or index >= len(entries):
        return False
    entries.pop(index)
    path = _path(cfg)
    if entries:
        path.write_text("".join(f"- {entry}\n" for entry in entries), encoding="utf-8")
    elif path.exists():
        path.unlink()
    return True


def edit(cfg, index, note):
    note = " ".join(str(note).split()).strip(" .")[:MAX_NOTE_CHARS]
    entries = list_notes(cfg)
    if not note or not isinstance(index, int) or index < 0 or index >= len(entries):
        return False
    entries[index] = note
    path = _path(cfg)
    path.write_text("".join(f"- {entry}\n" for entry in entries), encoding="utf-8")
    return True


def note_from_message(text):
    """Accept explicit natural-language or slash-command memory requests."""
    value = text.strip()
    if value.casefold().startswith("niko, "):
        value = value[6:].lstrip()

    lowered = value.casefold()
    for prefix in ("/remember ", "remember that ", "remember: "):
        if lowered.startswith(prefix):
            return value[len(prefix):].strip()
    return None


def note_from_self_disclosure(text):
    """Remember a clearly stated user name and optional preferred nickname."""
    value = " ".join(text.split())
    name_pattern = r"([A-Za-z][A-Za-z'-]*(?:\s+[A-Za-z][A-Za-z'-]*){0,2})"
    name_match = re.search(
        rf"\bmy name is\s+{name_pattern}(?=,|[.!?;:]|$|\s+(?:and|but|you can call me)\b)",
        value,
        re.IGNORECASE,
    )
    if not name_match:
        return None

    name = name_match.group(1).strip()
    nickname_match = re.search(
        rf"\b(?:you can call me|call me|i go by)\s+{name_pattern}(?=,|[.!?;:]|$|\s+(?:and|but)\b)",
        value,
        re.IGNORECASE,
    )
    nickname = nickname_match.group(1).strip() if nickname_match else name
    if nickname.casefold() == name.casefold():
        return f"The user's name is {name}."
    return f"The user's name is {name}; they prefer to be called {nickname}."
