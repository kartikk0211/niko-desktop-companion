"""Niko's voice: free Fish Audio anime TTS with local speech fallbacks."""
import io
import os
import sys

import numpy as np
import requests
import soundfile as sf

from niko.config import ROOT

VOICE_FILE = ROOT / "client" / "audio" / "niko.wav"


def _voice(engine, cfg):
    needle = cfg["sapi"].get("voice_contains", "").casefold()
    voices = engine.getProperty("voices")
    selected = next((voice for voice in voices if needle in voice.name.casefold()), None)
    if selected is None and voices:
        selected = voices[0]
    if selected is None:
        raise RuntimeError("Windows has no installed speech voice")
    engine.setProperty("voice", selected.id)
    engine.setProperty("rate", cfg["sapi"].get("rate", 176))
    return selected.name


def check(cfg):
    mode = cfg["tts"]
    if mode == "fish":
        if not os.getenv("FISH_API_KEY"):
            sys.exit("[setup] FISH_API_KEY is missing. Add your existing Fish Audio key to .env.")
        if not cfg.get("fish", {}).get("voice_id"):
            sys.exit("[setup] FISH_VOICE_ID is missing. Add a voice ID you are allowed to use to .env.")
        print(f"[setup] Fish Audio free voice ready: {cfg['fish']['voice_name']}")
        return
    if mode == "sapi":
        try:
            import pyttsx3

            engine = pyttsx3.init("sapi5")
            voice_name = _voice(engine, cfg)
            engine.stop()
        except Exception as exc:
            sys.exit(f"[setup] Local Windows voice is unavailable: {exc}")
        print(f"[setup] Offline voice ready: {voice_name}")


def speak(text, cfg, emotion="relaxed"):
    """Synthesize her reply as a WAV for the avatar page."""
    if cfg["tts"] == "fish":
        pace = {"happy": 1.07, "surprised": 1.05, "sad": 0.94, "angry": 0.99}.get(emotion, 1.0)
        voice_settings = {**cfg["fish"], "speed": cfg["fish"].get("speed", 1.02) * pace}
        audio = _fish(text, voice_settings)
        data, sample_rate = sf.read(io.BytesIO(audio), dtype="float32")
        VOICE_FILE.parent.mkdir(parents=True, exist_ok=True)
        sf.write(VOICE_FILE, data, sample_rate)
        print(f"[tts] Fish Audio: {len(data) / sample_rate:.1f}s of anime voice")
        return VOICE_FILE

    if cfg["tts"] != "sapi":
        raise RuntimeError(f"Unsupported audio voice mode: {cfg['tts']}")
    import pyttsx3

    VOICE_FILE.parent.mkdir(parents=True, exist_ok=True)
    engine = pyttsx3.init("sapi5")
    _voice(engine, cfg)
    engine.save_to_file(text, str(VOICE_FILE))
    engine.runAndWait()
    engine.stop()
    data, sample_rate = sf.read(VOICE_FILE)
    sf.write(VOICE_FILE, data, sample_rate)
    print(f"[tts] offline Windows voice: {len(data) / sample_rate:.1f}s of audio")
    return VOICE_FILE


def _fish(text, settings):
    chunks = _split_text(text, 450)
    audio_parts = []
    sample_rate = None
    channels = None
    for chunk in chunks:
        response = requests.post(
            "https://api.fish.audio/v1/tts",
            headers={
                "Authorization": f"Bearer {os.getenv('FISH_API_KEY')}",
                "model": settings.get("model", "s2.1-pro-free"),
            },
            json={
                "text": chunk,
                "reference_id": settings["voice_id"],
                "temperature": settings.get("temperature", 0.8),
                "top_p": settings.get("top_p", 0.7),
                "prosody": {
                    "speed": settings.get("speed", 1.02),
                    "volume": settings.get("volume", 0),
                    "normalize_loudness": True,
                },
                "format": "wav",
                "sample_rate": 44100,
                "latency": settings.get("latency", "normal"),
            },
            timeout=120,
        )
        response.raise_for_status()
        data, current_rate = sf.read(io.BytesIO(response.content), dtype="float32")
        if sample_rate is None:
            sample_rate = current_rate
            channels = 1 if data.ndim == 1 else data.shape[1]
        elif current_rate != sample_rate or (1 if data.ndim == 1 else data.shape[1]) != channels:
            raise RuntimeError("Fish Audio returned inconsistent audio formats across speech chunks")
        if audio_parts:
            silence_shape = (int(sample_rate * 0.14),) if channels == 1 else (int(sample_rate * 0.14), channels)
            audio_parts.append(np.zeros(silence_shape, dtype="float32"))
        audio_parts.append(data)

    if len(chunks) == 1:
        # Keep Fish's original clip; speak() will normalize it for the avatar player.
        return response.content
    combined = np.concatenate(audio_parts, axis=0)
    output = io.BytesIO()
    sf.write(output, combined, sample_rate, format="WAV")
    return output.getvalue()


def _split_text(text, max_chars):
    remaining = text.strip()
    chunks = []
    while len(remaining) > max_chars:
        boundaries = [remaining.rfind(mark, 0, max_chars) for mark in (". ", "! ", "? ", "; ")]
        sentence_boundary = max(boundaries, default=-1)
        cut = sentence_boundary + 1 if sentence_boundary >= max_chars // 2 else remaining.rfind(" ", 0, max_chars)
        if cut <= 0:
            cut = max_chars
        chunks.append(remaining[:cut].strip())
        remaining = remaining[cut:].strip()
    if remaining:
        chunks.append(remaining)
    return chunks
