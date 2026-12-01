# Architecture and data flow

This document describes the Windows application at a high level. Niko is a local desktop program with a browser-based interface; the browser page is served from the PC and is not a hosted web service.

## Component map

```mermaid
flowchart LR
    User[User] --> UI[Browser UI in client/]
    UI <--> Server[Python viewer server\n127.0.0.1:8080]
    Desktop[Electron desktop windows] --> UI
    Server <--> Main[main.py chat loop]
    Main --> LLM[niko/llm.py]
    LLM --> Local[llama.cpp + local Qwen\n127.0.0.1:11435]
    LLM -. optional hosted chat .-> Groq[Groq API]
    Main --> ASR[niko/asr.py\nFaster-Whisper local]
    Main --> TTS[niko/tts.py]
    TTS -. optional hosted speech .-> Fish[Fish Audio]
    UI --> Avatar[VRM renderer and local motions]
    Main --> State[Local chat, memory, and preferences]
```

The Python process owns chat, model selection, memory, voice input/output, and local helper features. The browser client renders the avatar and chat interface. Electron adds desktop windows and window-specific capture controls; it does not contain the language model.

## Startup sequence

1. A launcher starts `main.py` with browser, microphone, or desktop options.
2. Niko reads `character_config.yaml` and optional credentials from `.env`.
3. The local viewer serves the client at `127.0.0.1:8080`. In local chat mode, `llama.cpp` serves the Qwen model at `127.0.0.1:11435`.
4. The client loads the configured VRM file and the animation manifest. Avatar and motion files stay in local asset folders and are not part of the repository.
5. Chat requests pass to the selected model. The default `auto` provider uses local Qwen unless a Groq key is configured.

## Provider and privacy boundaries

| Data or feature | Processing path |
| --- | --- |
| Ordinary chat | Local Qwen by default. If Groq is enabled, the prompt, recent chat context, and relevant saved memory can be sent to Groq. |
| Voice input | Faster-Whisper runs on the PC and converts microphone audio to text locally. |
| Voice output | Browser speech stays in the browser. Fish Audio receives Niko's reply text only when Fish is configured. |
| Screen Watch | The chosen window is captured in the client and processed with local English OCR. Extracted text is handled by the local model, remains in a small in-memory buffer, and is not added to chat history. |
| Clipboard and folder helpers | Run only after the user asks. These use the local model and are not saved to chat history. Folder search is limited to the selected folder. |
| Study Buddy | Pasted notes and selectable PDF text go to the configured chat model; with Groq selected, that provider receives the extracted text. |
| Persistent state | Chat history, memory notes, preferences, and local settings remain in ignored files beside the application. |

The application binds its local viewer and model server to loopback addresses. Optional cloud providers still receive the data listed above; review their current terms and the content being sent before enabling them.

## Main folders

- `main.py`: process startup, message routing, command handling, and feature coordination.
- `niko/`: model provider, local state, text cleanup, speech recognition, text-to-speech, viewer server, and file helpers.
- `client/`: avatar renderer, browser chat, controls, scenes, expressions, and feature panels.
- `desktop/`: Electron windows, preload bridge, and operating-system window integration.
- `character_files/`: user-supplied avatar models; ignored by Git except for its setup note.
- `client/animations/`: manifest and local motion files; motion files are ignored by Git.

## Persistent data and downloads

The root `.gitignore` excludes `.env`, chat history, memory, preferences, generated WAVs, VRM/VRMA/VMD and costume files, downloaded GGUF model weights, and the llama.cpp runtime. `uv.lock` and `desktop/package-lock.json` are tracked so dependency installs use the checked-in versions.

`Setup Niko Local AI.ps1` downloads the selected CPU runtime and model. `Setup Niko Desktop.bat` installs Electron dependencies when requested. Neither installer adds personal avatar, motion, voice, or provider files to Git.
