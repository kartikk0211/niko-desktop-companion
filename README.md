![Project Niko banner](docs/banner.png)

# 🌸 Niko Desktop Companion

**Meet Niko:** a customizable 3D companion for your Windows desktop. Chat with her in a browser, or keep her nearby in an optional transparent desktop overlay. Give her a compatible VRM avatar, choose how she speaks, add expressions and motion clips, and let her keep selected preferences in local memory. 💬🎙️🎭

The project is designed to work without a dedicated graphics card: its default language model runs on the **CPU**, with a small quantized model intended for modest PCs. You can keep chat local, or optionally connect a hosted chat provider. 🖥️⚙️

Niko is built as a personal, configurable companion rather than a fixed character app. The source includes the browser experience, optional Electron desktop overlay, chat and voice integrations, avatar controls, animation hooks, memory, and helper features such as study tools and opt-in screen reading. ✨

> This repository contains the application source. Avatar, motion, voice, and language-model files are supplied or downloaded separately and are not included in the GitHub project.

## Contents

[Features](#features) · [Requirements](#requirements) · [Quick start](#quick-start) · [Controls](#controls-at-a-glance) · [Configure](#configure) · [Privacy](#privacy-and-data-flow) · [Architecture](#architecture) · [Troubleshooting](#troubleshooting) · [Contributing](#contributing-and-license)

## Features

| Area | What Niko can do |
| --- | --- |
| 💬 Chat | Talk in English by typing or using the optional microphone. Start with the local Qwen model, or choose hosted Groq replies when configured. |
| 👗 Avatar | Show a compatible VRM in the browser or as an always-on-top desktop companion. Change outfits by adding compatible VRM models; explore expressions, gestures, and idle poses. |
| 💃 Motion | Play installed VRMA clips manually or allow selected clips to run while idle. Procedural motion provides simple movement when no animation pack is installed. |
| 🎙️ Voice | Use Fish Audio when configured, with browser speech as a fallback. English speech recognition uses Faster-Whisper locally. |
| 🧠 Memory | Keep chat history and editable notes on your PC so Niko can recall preferences between sessions. |
| 📖 Study and files | Ask about pasted notes or text-based PDFs, search one selected folder, summarize copied text, or save code in Niko's limited workspace. |
| 👀 Screen Watch | Opt in to read visible text from one selected window. OCR and replies use the local model; Watch stops when turned off or when Niko exits. |
| 🧰 Desktop tools | Optionally enable app shortcuts, media controls, wake-word listening, focus sessions, and reminders in Extras. |

For the full control list and detailed behavior, see [LOCAL_SETUP.md](LOCAL_SETUP.md).

## Requirements

- Windows 10 or 11, 64-bit.
- Python 3.13 and [uv](https://docs.astral.sh/uv/) for the application environment.
- Node.js LTS only for the Electron desktop overlay.
- Internet for installing dependencies and downloading the local runtime and model. Optional hosted services also need internet.
- A compatible VRM file for the avatar. A microphone is optional.

The local chat model uses the CPU. A stronger processor can improve response speed, but an Intel integrated GPU or other dedicated GPU is not required.

## Quick start

### 1. Get the source and install Python packages

Open PowerShell and run:

```powershell
git clone https://github.com/kartikk0211/niko-desktop-companion.git
cd niko-desktop-companion
uv sync
Copy-Item .env.example .env
```

If `.env` already exists, keep it rather than copying over it. Do not commit this file; `.gitignore` excludes it.

### 2. Add an avatar

Place a VRM model you are licensed to use under `character_files/`, then update `vrm_model` in `character_config.yaml` to its relative path. For example:

```yaml
vrm_model: character_files/my_avatar.vrm
```

The repository intentionally excludes avatar files. See [character_files/README.md](character_files/README.md) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

### 3. Download the local chat runtime

Double-click **Setup Niko Local AI.bat** and wait for it to finish. It downloads the CPU runtime and the current Qwen 1.7B quantized model (about 1.28 GB). Run setup again if a download is interrupted.

### 4. Start Niko

- **Browser:** double-click **Start Niko.bat**. The companion opens at `http://127.0.0.1:8080/`. Keep the launcher open while chatting; do not open `client/index.html` directly.
- **Desktop:** install Node.js LTS, run **Setup Niko Desktop.bat** once, then double-click **Start Niko Desktop.bat**. The transparent avatar and a separate chat window appear.

For microphone permissions, avatar positioning, expressions, animation setup, startup shortcuts, and troubleshooting, use the [detailed setup guide](LOCAL_SETUP.md).

## Controls at a glance

The desktop companion supports these global shortcuts:

| Shortcut | Action |
| --- | --- |
| `Ctrl+Alt+Shift+V` | Start or stop voice input. |
| `Ctrl+Alt+Shift+C` | Hide or restore the chat window. |
| `Ctrl+Alt+Shift+M` | Enter or leave avatar move/resize mode. |
| `Ctrl+Alt+Shift+S` | Toggle the seated or standing pose. |
| `Ctrl+Alt+Shift+H` | Hide or show the avatar. |
| `Ctrl+Alt+Shift+R` | Restore the avatar if it is off-screen. |
| `Ctrl+Alt+Shift+Q` | Close the desktop companion. |

You can also type or say ordinary media requests such as `pause youtube`, `next video`, `increase volume`, or `decrease volume`. Commands are case-insensitive. To save a memory note, begin with `remember that`; use `/memory` or `/forget` to manage notes. Type `/poses` to list available motions or `/pose wink` to trigger one. See [LOCAL_SETUP.md](LOCAL_SETUP.md) for the complete command list and limitations.

## Configure

### Chat and voice providers

Local chat and browser speech work without API credentials. Optional providers are configured in the private `.env` file:

| Variable | Purpose | Data sent outside the PC |
| --- | --- | --- |
| `GROQ_API_KEY` | Enables hosted chat when `llm_provider` is `auto` or `groq`. Leave blank for the local Qwen model. | The chat prompt, recent conversation context, and relevant memory are sent to Groq. |
| `FISH_API_KEY` | Enables Fish Audio speech generation. | Niko's reply text is sent to Fish Audio to create speech. |
| `FISH_VOICE_ID` | Selects a voice you are allowed to use with Fish Audio. | The voice reference is used by Fish Audio; this project does not publish your ID. |

Provider availability, limits, privacy, and pricing can change. Check each provider's current terms before enabling it. Keep credentials and personal voice IDs in `.env`, never in `character_config.yaml` or a public issue.

### Character and animation settings

- `character_config.yaml` sets the model path, personality, local model options, voice mode, and language settings.
- `client/animations/manifest.json` lists compatible motion clips. The `.vrma`/`.vmd` files themselves are not included; add only files you have permission to use.
- The wardrobe switches between complete VRM models. To change outfits, export additional compatible VRM files and import them in Niko's Wardrobe panel.

See [LOCAL_SETUP.md](LOCAL_SETUP.md) for pose controls and the full animation workflow.

## Privacy and data flow

Niko is designed to keep personal data in the project folder by default. Optional providers and features have different data paths:

| Feature | Default handling |
| --- | --- |
| Chat, history, memory, preferences | Stored locally. With Groq enabled, the prompt and recent context are sent to Groq. |
| Speech input | Faster-Whisper processes microphone audio locally. |
| Fish Audio speech | Sends Niko's response text to Fish Audio; it does not send the microphone recording. |
| Screen Watch | Captures the selected window for local OCR; extracted visible text is sent only to the local model and is not saved in chat history. |
| Study Buddy | Reads pasted text or selectable PDF text in the browser. The extracted study material goes to the configured chat model, which may be Groq if enabled. |
| Clipboard and folder helpers | Used only when requested and processed by the local model. Folder access is limited to the folder selected by the user. |

Local files such as `chat_history.json`, `niko_memory.txt`, `niko_preferences.json`, `.env`, model downloads, and generated voice files are excluded by `.gitignore`. Review visible content before enabling Watch, and turn it off when finished.

## Project layout

| Path | Purpose |
| --- | --- |
| `main.py` | Starts Niko and connects the chat loop to the browser or desktop UI. |
| `niko/` | Chat provider, memory, voice, speech recognition, local file helpers, and viewer server. |
| `client/` | Browser avatar, chat interface, expressions, motion controls, and companion features. |
| `desktop/` | Electron windows for the transparent overlay and separate chat panel. |
| `character_config.yaml` | Character behavior and runtime settings. |
| `.env.example` | Blank template for optional provider credentials. |
| `Setup Niko Local AI.ps1` | Downloads the CPU runtime and local Qwen model. |
| `LOCAL_SETUP.md` | Detailed controls, setup, voice, animation, and troubleshooting guide. |
| `docs/ARCHITECTURE.md` | Component map and local/hosted data flows. |
| `THIRD_PARTY_NOTICES.md` | Asset and provider licensing notes. |

## Architecture

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the component diagram, startup sequence, local data storage, and the points where optional providers receive data.

## Troubleshooting

| Problem | First thing to check |
| --- | --- |
| Browser says it cannot connect | Start **Start Niko.bat** and open `http://127.0.0.1:8080/`; do not use a `file:///` URL. |
| Avatar is blank or fails to load | Confirm a compatible `.vrm` exists under `character_files/` and that `vrm_model` points to it. |
| Chat starts in demo mode | Run **Setup Niko Local AI.bat** and confirm the model download completed. |
| Fish Audio is unavailable | Check `FISH_API_KEY` and `FISH_VOICE_ID` in `.env`; Niko should fall back to browser speech. |
| Desktop overlay does not start | Run **Setup Niko Desktop.bat** after installing Node.js LTS. |
| Microphone is unavailable | Allow microphone access in Windows and the browser/Electron window, then restart Niko. |

More fixes and controls are in [LOCAL_SETUP.md](LOCAL_SETUP.md).

## Contributing and license

Focused bug reports and pull requests are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) and use the [GitHub issue templates](.github/ISSUE_TEMPLATE/) to report problems clearly. Do not post keys, chat history, personal screenshots, or assets you cannot redistribute.

The source code uses the MIT license in [LICENSE](LICENSE), retaining its original copyright notice. VRM avatars, animation packs, voice references, language-model weights, and other external services have their own terms; the source license does not grant rights to those assets. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
