"""Explicit, read-only access to the Windows text clipboard."""
import ctypes
import os


MAX_CLIPBOARD_CHARS = 20000
CF_UNICODETEXT = 13


def read_text():
    """Read Unicode text only when called by an explicit user action."""
    if os.name != "nt":
        raise RuntimeError("Clipboard reading is available in the Windows desktop app.")
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    user32.OpenClipboard.argtypes = [ctypes.c_void_p]
    user32.OpenClipboard.restype = ctypes.c_bool
    user32.GetClipboardData.argtypes = [ctypes.c_uint]
    user32.GetClipboardData.restype = ctypes.c_void_p
    user32.CloseClipboard.restype = ctypes.c_bool
    kernel32.GlobalLock.argtypes = [ctypes.c_void_p]
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]
    kernel32.GlobalUnlock.restype = ctypes.c_bool

    if not user32.OpenClipboard(None):
        raise RuntimeError("Windows is busy with the clipboard. Try again in a moment.")
    handle = None
    pointer = None
    try:
        handle = user32.GetClipboardData(CF_UNICODETEXT)
        if not handle:
            raise RuntimeError("The clipboard does not contain copied text.")
        pointer = kernel32.GlobalLock(handle)
        if not pointer:
            raise RuntimeError("I couldn't read the copied text. Try copying it again.")
        wide_text = ctypes.cast(pointer, ctypes.POINTER(ctypes.c_wchar))
        chars = []
        for index in range(MAX_CLIPBOARD_CHARS):
            char = wide_text[index]
            if char == "\0":
                break
            chars.append(char)
        return "".join(chars).strip()
    finally:
        if pointer:
            kernel32.GlobalUnlock(handle)
        user32.CloseClipboard()
