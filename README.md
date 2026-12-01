# Niko Desktop Companion

Niko is a Windows-first virtual companion with a 3D VRM avatar, browser chat, and an optional transparent desktop overlay. It can run its chat model locally on the CPU, so a dedicated graphics card is not required.

## What it includes

- Local chat with a small Qwen model served by `llama.cpp`; Groq is an optional hosted alternative.
- Browser chat and an optional Electron desktop companion.
- English keyboard chat, optional local speech recognition, and configurable speech output.
- User-provided VRM avatars and locally installed VRMA animations.
- Local conversation history and editable memory.
- Optional, explicitly enabled screen watching for one selected app window.

## Requirements

- Windows 10 or 11, 64-bit.
- Python 3.13 and [uv](https://docs.astral.sh/uv/).
- Node.js LTS only if you want the desktop overlay.
- Internet for the initial runtime/model downloads and any optional hosted services.

The default chat model runs on the CPU. A dedicated NVIDIA or AMD GPU is not required; response speed depends on the computer's processor and memory.

## Set up

1. Clone this repository and open PowerShell in its folder.
2. Install the Python dependencies and create the local environment:

   ```powershell
   uv sync
   ```

3. Create your private settings file:

   ```powershell
   Copy-Item .env.example .env
   ```

   The local chat model and built-in browser speech fallback do not need API keys. Optional hosted chat and Fish Audio speech need their own credentials and provider accounts. Put those values only in `.env`.

4. Add an avatar you are licensed to use as a `.vrm` file under `character_files/`. Set its path in `character_config.yaml` under `vrm_model`.
5. Double-click **Setup Niko Local AI.bat** and let it download the CPU runtime and chat model. The current model download is about 1.28 GB.
6. Double-click **Start Niko.bat** to open the browser companion at `http://127.0.0.1:8080/`.

To use the desktop overlay, install Node.js LTS, then run **Setup Niko Desktop.bat** once and **Start Niko Desktop.bat**. The browser version works without Electron.

For detailed controls, voice, memory, animations, accessibility, and troubleshooting, see [LOCAL_SETUP.md](LOCAL_SETUP.md).

## Privacy and local data

Conversation history, memory, preferences, downloaded models, avatars, animation files, and voice recordings are local and excluded from Git. The `.env` file is also excluded.

The default chat backend is local. If you configure Groq, chat text is sent to that provider. If you configure Fish Audio, Niko's reply text is sent there to generate speech. Optional speech recognition runs locally. Screen Watch reads visible text from the single window you select and uses the local model; it does not save screen captures or add extracted text to chat history. Review the settings and provider terms before enabling online services.

## Bring your own avatar and animations

This repository does not include VRM models, costumes, VRMA/VMD motions, or voice samples. Put your own compatible avatar in `character_files/`, and place animations you have permission to use in `client/animations/`. The animation manifest is at `client/animations/manifest.json`. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) and keep each asset's license or terms with your local copy.

## License

The source code is covered by [MIT](LICENSE), which preserves the original copyright notice. Avatars, animation packs, models, voices, and other downloaded assets are separate works and may have different terms; they are not covered by the source-code license.

## Contributing

Bug reports and focused pull requests are welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md) first, and never attach API keys, chat logs, personal screenshots, or asset files you do not have permission to redistribute.
