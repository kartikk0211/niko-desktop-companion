"""Local VRM model catalog used by Niko's wardrobe picker."""
from pathlib import Path

from niko.config import ROOT

MODEL_DIRECTORY = ROOT / "character_files"
_WINDOWS_RESERVED = {"con", "prn", "aux", "nul"} | {f"com{i}" for i in range(1, 10)} | {f"lpt{i}" for i in range(1, 10)}


def safe_filename(value):
    if not isinstance(value, str) or not value or len(value) > 120:
        return False
    path = Path(value)
    stem = path.stem
    return (
        path.name == value
        and value.lower().endswith(".vrm")
        and stem not in {"", ".", ".."}
        and stem == stem.strip()
        and not stem.endswith(".")
        and not any(char in value for char in '<>:"/\\|?*')
        and not any(ord(char) < 32 for char in value)
        and stem.casefold() not in _WINDOWS_RESERVED
    )


def models(cfg=None):
    directory = MODEL_DIRECTORY.resolve()
    result = []
    try:
        candidates = sorted(
            (path for path in directory.iterdir() if path.suffix.lower() == ".vrm"),
            key=lambda path: path.name.casefold(),
        )
    except OSError:
        candidates = []
    for path in candidates:
        if not safe_filename(path.name) or path.is_symlink() or not path.is_file():
            continue
        if path.resolve().parent != directory:
            continue
        result.append({"id": path.name, "label": path.stem.replace("_", " ").replace("-", " ")})
    if cfg:
        configured = (ROOT / cfg.get("vrm_model", "")).resolve()
        try:
            is_in_model_folder = configured.parent == directory
        except OSError:
            is_in_model_folder = False
        if is_in_model_folder and configured.is_file() and safe_filename(configured.name) \
                and not any(item["id"] == configured.name for item in result):
            result.append({"id": configured.name, "label": configured.stem.replace("_", " ").replace("-", " ")})
    return result


def resolve(filename, cfg=None):
    if not any(item["id"] == filename for item in models(cfg)):
        return None
    path = MODEL_DIRECTORY / filename
    try:
        if path.is_symlink() or path.resolve().parent != MODEL_DIRECTORY.resolve() or not path.is_file():
            return None
    except OSError:
        return None
    return path
