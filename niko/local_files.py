"""Bounded, read-only text extraction from one user-approved folder."""
from pathlib import Path
import os
import re
import stat
import zipfile
import xml.etree.ElementTree as ET


TEXT_SUFFIXES = {
    ".txt", ".md", ".csv", ".json", ".yaml", ".yml", ".ini", ".log",
    ".py", ".js", ".html", ".htm", ".css", ".xml", ".toml",
}
SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", "cache", "caches"}
MAX_FILES = 80
MAX_FILE_BYTES = 1_000_000
MAX_FOLDER_CHARS = 12000


def _is_link_or_reparse(path):
    try:
        info = path.stat(follow_symlinks=False)
        reparse = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
        return path.is_symlink() or bool(getattr(info, "st_file_attributes", 0) & reparse)
    except OSError:
        return True


def _is_hidden(path):
    if path.name.startswith("."):
        return True
    try:
        hidden = getattr(stat, "FILE_ATTRIBUTE_HIDDEN", 0)
        return bool(getattr(path.stat(follow_symlinks=False), "st_file_attributes", 0) & hidden)
    except OSError:
        return True


def approve_folder(raw_path):
    """Return the canonical folder only when it exists and is not a symlink."""
    folder = Path(str(raw_path).strip().strip('"'))
    if not folder.is_absolute() or _is_link_or_reparse(folder):
        raise ValueError("Choose an existing folder on this PC.")
    folder = folder.resolve(strict=True)
    if not folder.is_dir():
        raise ValueError("Choose a folder, not a file.")
    return folder


def _inside(root, candidate):
    try:
        candidate.relative_to(root)
        return True
    except ValueError:
        return False


def _read_docx(path):
    with zipfile.ZipFile(path) as archive:
        try:
            info = archive.getinfo("word/document.xml")
        except KeyError:
            return ""
        if info.file_size > MAX_FILE_BYTES:
            return ""
        root = ET.fromstring(archive.read(info))
    chunks = []
    for node in root.iter():
        if node.tag.endswith("}t") and node.text:
            chunks.append(node.text)
        elif node.tag.endswith("}p"):
            chunks.append("\n")
    return "".join(chunks)


def collect(folder_path):
    """Read supported text and DOCX files beneath the approved root, never following links."""
    root = approve_folder(folder_path)
    collected = []
    total_chars = 0
    for current, dirnames, filenames in os.walk(root, followlinks=False):
        current_path = Path(current)
        dirnames[:] = [
            name for name in sorted(dirnames)
            if name.casefold() not in SKIP_DIRS
            and not _is_hidden(current_path / name)
            and not _is_link_or_reparse(current_path / name)
        ]
        for filename in sorted(filenames):
            path = current_path / filename
            suffix = path.suffix.casefold()
            if _is_hidden(path) or (suffix not in TEXT_SUFFIXES and suffix != ".docx"):
                continue
            if _is_link_or_reparse(path):
                continue
            try:
                resolved = path.resolve(strict=True)
                if not _inside(root, resolved) or not resolved.is_file():
                    continue
                if resolved.stat().st_size > MAX_FILE_BYTES:
                    continue
                if suffix == ".docx":
                    content = _read_docx(resolved)
                else:
                    content = resolved.read_text(encoding="utf-8-sig", errors="replace")
            except (OSError, RuntimeError, ValueError, zipfile.BadZipFile, ET.ParseError):
                continue
            content = content.replace("\x00", "")
            content = content[:MAX_FOLDER_CHARS]
            if not content.strip():
                continue
            relative = str(resolved.relative_to(root))
            remaining = MAX_FOLDER_CHARS - total_chars
            if remaining <= 0:
                return collected
            content = content[:remaining]
            collected.append((relative, content))
            total_chars += len(content)
            if len(collected) >= MAX_FILES or total_chars >= MAX_FOLDER_CHARS:
                return collected
    return collected


def search(folder_path, query):
    """Find query occurrences and return short local excerpts."""
    terms = [part.casefold() for part in re.findall(r"[\w'-]+", str(query)) if len(part) > 1]
    if not terms:
        raise ValueError("Type a word or phrase to search for.")
    matches = []
    for name, content in collect(folder_path):
        lowered = content.casefold()
        for term in terms:
            start = 0
            while len(matches) < 12:
                index = lowered.find(term, start)
                if index < 0:
                    break
                left = max(0, index - 100)
                right = min(len(content), index + len(term) + 180)
                matches.append((name, " ".join(content[left:right].split())))
                start = index + len(term)
            if len(matches) >= 12:
                break
        if len(matches) >= 12:
            break
    return matches
