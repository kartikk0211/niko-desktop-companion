"""Her ears: record your voice (push-to-talk) and turn it into text.

asr: local -> Faster-Whisper on your PC
asr: groq  -> Groq's online Whisper
"""
import io
import os
import queue
import re
import threading
import time

import numpy as np
import sounddevice as sd
import soundfile as sf
from faster_whisper import WhisperModel
from openai import OpenAI

from niko.config import need_key

SAMPLE_RATE = 16000                # what Whisper expects
WHISPER_MODEL = "base.en"          # bigger = more accurate, slower: small.en, medium.en
WHISPER_DEVICE = "cpu"             # "cuda" for an NVIDIA GPU (needs CUDA + cuDNN)
GROQ_MODEL = "whisper-large-v3-turbo"

_whisper = None  # Faster-Whisper model, loaded once by check()
_whisper_lock = threading.Lock()
_wake_lock = threading.Lock()
_wake_stop = None
_wake_paused_until = 0.0
_wake_followup_extension_until = 0.0
_wake_thread = None


def check(cfg):
    global _whisper
    if cfg["asr"] == "groq":
        need_key("GROQ_API_KEY", "asr: groq")
    else:
        print(f"[asr] loading Faster-Whisper {WHISPER_MODEL} on {WHISPER_DEVICE} (first run downloads it)...")
        with _whisper_lock:
            if _whisper is None:
                _whisper = WhisperModel(WHISPER_MODEL, device=WHISPER_DEVICE, compute_type="int8")


def record():
    """Push-to-talk: Enter to start, Enter to stop. Returns WAV bytes, or None if nothing was recorded."""
    input("\nPress ENTER to talk...")
    chunks = []
    with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="float32",
                        callback=lambda data, *_: chunks.append(data.copy())):
        input("Recording... press ENTER to stop")
    if not chunks:
        return None
    audio = np.concatenate(chunks)
    print(f"[asr] recorded {len(audio) / SAMPLE_RATE:.1f}s")
    wav = io.BytesIO()
    sf.write(wav, audio, SAMPLE_RATE, format="WAV")
    return wav.getvalue()


def transcribe(wav_bytes, cfg):
    if cfg["asr"] == "groq":
        groq = OpenAI(api_key=os.getenv("GROQ_API_KEY"), base_url="https://api.groq.com/openai/v1")
        text = groq.audio.transcriptions.create(model=GROQ_MODEL, file=("you.wav", wav_bytes)).text
    else:
        with _whisper_lock:
            segments, _ = _whisper.transcribe(io.BytesIO(wav_bytes))
            text = "".join(s.text for s in segments)  # each segment already starts with a space
    return text.strip()


def pause_wake_listener_for(seconds):
    """Temporarily ignore the microphone while Niko's voice is playing."""
    global _wake_paused_until
    _wake_paused_until = max(_wake_paused_until, time.monotonic() + max(0.0, min(30.0, seconds)))


def extend_wake_listener_followups(seconds=45.0):
    """Keep hands-free follow-up listening available after Niko finishes speaking."""
    global _wake_followup_extension_until
    _wake_followup_extension_until = max(
        _wake_followup_extension_until,
        time.monotonic() + max(0.0, min(60.0, seconds)),
    )


def resume_wake_listener():
    """Resume wake-word listening immediately after speech is stopped early."""
    global _wake_paused_until
    _wake_paused_until = 0.0


def stop_wake_listener():
    global _wake_stop, _wake_thread, _wake_followup_extension_until
    with _wake_lock:
        if _wake_stop is not None:
            _wake_stop.set()
        _wake_stop = None
        _wake_thread = None
        _wake_followup_extension_until = 0.0


def start_wake_listener(cfg, on_event, hands_free_followups=False):
    """Listen locally for the word Niko using the already-configured Whisper CPU model."""
    global _wake_stop, _wake_thread, _wake_paused_until, _wake_followup_extension_until
    stop_wake_listener()
    _wake_paused_until = 0.0
    _wake_followup_extension_until = 0.0
    local_cfg = dict(cfg)
    local_cfg["asr"] = "local"
    stop_event = threading.Event()

    def worker():
        try:
            check(local_cfg)
            frames = queue.Queue(maxsize=80)

            def receive(data, _frame_count, _time_info, _status):
                try:
                    frames.put_nowait(data[:, 0].copy())
                except queue.Full:
                    pass

            with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="float32",
                                blocksize=1600, callback=receive):
                captured = []
                silence_blocks = 0
                active = False
                interrupt_captured = []
                interrupt_silence = 0
                interrupt_active = False
                awaiting_command_until = 0.0
                print("[asr] local wake word is ready (say 'Niko')")
                while not stop_event.is_set():
                    try:
                        block = frames.get(timeout=0.15)
                    except queue.Empty:
                        continue
                    if time.monotonic() < _wake_paused_until:
                        captured.clear()
                        active = False
                        silence_blocks = 0
                        energy = float(np.sqrt(np.mean(np.square(block))))
                        if energy >= 0.012:
                            interrupt_active = True
                            interrupt_silence = 0
                            interrupt_captured.append(block)
                        elif interrupt_active:
                            interrupt_captured.append(block)
                            interrupt_silence += 1
                        if interrupt_active and (interrupt_silence >= 8 or len(interrupt_captured) >= 75):
                            audio = np.concatenate(interrupt_captured)
                            interrupt_captured.clear()
                            interrupt_active = False
                            interrupt_silence = 0
                            if len(audio) >= int(SAMPLE_RATE * 0.45):
                                try:
                                    with _whisper_lock:
                                        segments, _ = _whisper.transcribe(
                                            audio, language="en", beam_size=1,
                                            condition_on_previous_text=False, vad_filter=False,
                                            initial_prompt="Niko",
                                        )
                                        interrupt_text = " ".join(segment.text.strip() for segment in segments).strip()
                                except Exception:
                                    interrupt_text = ""
                                if re.fullmatch(
                                        r"(?:hey\s+)?(?:niko|niko)[, .:-]+(?:stop|be quiet|quiet|pause|hold on)(?: speaking)?[.!]?",
                                        interrupt_text, re.IGNORECASE):
                                    awaiting_command_until = time.monotonic() + 45.0 if hands_free_followups else 0.0
                                    on_event("interrupt", "stop")
                        continue
                    interrupt_captured.clear()
                    interrupt_active = False
                    interrupt_silence = 0
                    energy = float(np.sqrt(np.mean(np.square(block))))
                    if energy >= 0.012:
                        active = True
                        silence_blocks = 0
                        captured.append(block)
                    elif active:
                        captured.append(block)
                        silence_blocks += 1
                    else:
                        continue
                    if active and (silence_blocks >= 8 or len(captured) >= 75):
                        audio = np.concatenate(captured)
                        captured.clear()
                        active = False
                        silence_blocks = 0
                        if len(audio) < int(SAMPLE_RATE * 0.30):
                            continue
                        try:
                            with _whisper_lock:
                                segments, _ = _whisper.transcribe(
                                    audio, language="en", beam_size=1,
                                    condition_on_previous_text=False, vad_filter=False,
                                    initial_prompt="Niko",
                                )
                                heard = " ".join(segment.text.strip() for segment in segments).strip()
                        except Exception as exc:
                            if not stop_event.is_set():
                                on_event("error", f"Local listening failed: {str(exc)[:140]}")
                            return
                        if stop_event.is_set():
                            return
                        if time.monotonic() < _wake_paused_until:
                            continue
                        now = time.monotonic()
                        if hands_free_followups and now < _wake_followup_extension_until:
                            awaiting_command_until = max(awaiting_command_until, _wake_followup_extension_until)
                        if awaiting_command_until and now <= awaiting_command_until:
                            if heard.casefold().strip(" .,!?") in {"stop listening", "that's all", "that is all", "never mind"}:
                                awaiting_command_until = 0.0
                                on_event("deactivated", "")
                                continue
                            if heard:
                                awaiting_command_until = now + 45.0 if hands_free_followups else 0.0
                                on_event("command", heard)
                            continue
                        awaiting_command_until = 0.0
                        match = re.match(r"^(?:hey\s+)?(?:niko|niko)\b[\s,.:;!?-]*(.*)$", heard, re.IGNORECASE)
                        if match:
                            command = match.group(1).strip()
                            if command:
                                awaiting_command_until = now + 45.0 if hands_free_followups else 0.0
                                on_event("command", command)
                            else:
                                awaiting_command_until = now + (45.0 if hands_free_followups else 12.0)
                                on_event("activated", "")
        except Exception as exc:
            if not stop_event.is_set():
                on_event("error", f"Could not start local wake listening: {str(exc)[:160]}")

    thread = threading.Thread(target=worker, name="NikoWakeWord", daemon=True)
    with _wake_lock:
        _wake_stop = stop_event
        _wake_thread = thread
    thread.start()
    return True


if __name__ == "__main__":
    # Talk into your mic and see what she hears: uv run python -m niko.asr
    from niko.config import load_config
    cfg = load_config()
    check(cfg)
    print("You said:", transcribe(record(), cfg))
