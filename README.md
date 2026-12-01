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
