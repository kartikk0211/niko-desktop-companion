# Set up Niko

## Guide contents

- [Requirements and Python setup](#requirements-and-python-setup)
- [One-time local model setup](#one-time-setup)
- [Browser chat](#chat-with-niko-in-the-browser)
- [Avatar motion and expressions](#move-and-change-her-expression)
- [Code workspace](#code-help-and-files)
- [Desktop companion](#put-niko-on-the-desktop)
- [Add VRMA animations](#add-full-body-animations)
- [Watch an app window](#let-niko-react-to-an-app)
- [Memory](#memory)
- [Extra features and commands](#new-chat-and-companion-controls)
- [Optional hosted chat](#optional-hosted-chat)

Niko can run chat locally with `llama.cpp` and the Qwen3 1.7B model on the CPU. Groq is an optional hosted chat service. Fish Audio speech is optional and uses an internet connection; when configured, Fish receives Niko's reply text to generate audio. If Fish is unavailable, Niko falls back to the browser's built-in English voice. Speech recognition uses Faster-Whisper locally. API providers have separate privacy, availability, and pricing terms.

Until the model download is done, `Start Niko.bat` automatically opens a small scripted showcase with the avatar and Fish Audio's anime voice. If Fish is unavailable, it switches to the browser's local English voice. The full AI chat starts automatically once the model is installed.

## Requirements and Python setup

Use Windows 10 or 11, Python 3.13, and [uv](https://docs.astral.sh/uv/). The desktop overlay also requires Node.js LTS. Open PowerShell in the repository folder and install the Python environment once:

```powershell
uv sync
Copy-Item .env.example .env
```

If `.env` already exists, keep it; do not replace it with the example. Leave optional keys blank for local chat and browser speech. Add `GROQ_API_KEY` only if you choose Groq, or add `FISH_API_KEY` and `FISH_VOICE_ID` if you choose Fish Audio. Never share `.env` or commit it to Git.

## One-time setup

1. Double-click **Setup Niko Local AI.bat** in this folder.
2. Leave the window open while it downloads the free CPU runtime (about 25 MB) and the model (about 1.28 GB). It checks the downloaded files before installing them. If the download is interrupted, run the same setup file again to continue.
3. When it says setup is complete, press a key to close the window.

## Chat with Niko in the browser

1. Double-click **Start Niko.bat**.
2. Wait for the browser companion page to open at `http://127.0.0.1:8080/companion.html`.
3. Click Niko once to enable her spoken replies. To talk, click **🎙 Talk**, speak, then click **■ Stop** to send; or type in the chat panel and press **Send**. The first voice use may download and load the free local English recognizer, so it can take longer and needs internet once.
4. Open **Extras** for Study Buddy, editable Memory, Mood and Activity modes, personality controls, Focus sessions, approved desktop shortcuts, music and video controls, routine settings, and mini-games. Study Buddy accepts pasted notes and text-based PDFs; scanned PDFs need OCR first. Extracted text is sent to whichever chat model is configured, so an online provider may receive it. The uploaded PDF itself is read locally in your browser.
5. Choose any dance or motion from **Dances & motions** to play it immediately. She still picks animations herself while idle unless you turn that option off in **Extras**.

In **Extras**, use **Wardrobe** to pick an installed VRM or import another `.vrm` file, then apply it. Imports are saved locally in `character_files`; each VRM is a complete avatar, so changing clothes requires a separate exported VRM model. The picker includes all VRM files already in that folder. Memory notes can be added, edited, removed, or cleared; mood and activity mode affect her replies. Focus sessions continue while the Extras window is closed and announce focus and break completion in chat. The `Ctrl+Alt+Shift+V` talk hotkey toggles voice in the desktop app; in a normal browser, keep the Niko chat page focused while using it. Desktop shortcuts are off by default: enable each allowed action in Extras before saying `open calculator`, `open notepad`, `open browser`, or `volume up`, `volume down`, `volume mute`. These are fixed local shortcuts and do not run arbitrary shell commands. Startup and return greetings are on by default. Idle movement stays on by default, while stretch and goodnight reminders are optional. Stretch reminders can be set to 30, 45, or 60 minutes; goodnight uses your Windows local time. Return, stretch, and goodnight reactions require the desktop app. The browser's existing **Watch** feature still reads only the selected app window.

### Add another outfit

Niko's wardrobe switches between complete avatar files; it cannot swap a clothing mesh on its own. To make outfit choices that keep Niko's character, use VRoid Studio's **Dress-Up** feature to dress the same base model, then export each look as its own `.vrm` file.

1. Open VRoid Studio and choose the **Dress-Up** tab, then **Get started** or **Create New**.
2. Choose **Add Base Model** and select the VRM Niko is currently using (or your saved `.vroid` project). For this setup, the current model is `character_files/Niko1.vrm`.
3. Choose **Add Costume** and select a compatible `.xwear` costume. Follow the fit prompt, then preview the model and refine the fit if needed. VRoid Studio's Dress-Up feature accepts VRM base models and XWear costumes; other costume formats may need conversion first.
4. Preview the model's animation in VRoid Studio. When it looks right, choose **Export VRM** at the top right, then export the dressed model as VRM 1.0. Save it with a new name such as `Niko_Blue_Dress.vrm` so the existing model stays available.
5. In Niko Chat, open **Extras** → **Wardrobe** → **Import VRM**, select the new file, and wait for the import to finish.
6. Choose the new model from the wardrobe list and click **Wear selected model**. Niko's avatar page reloads with that look, and the selected model is remembered next time.

Repeat steps 2–6 for each look. A costume asset needs to be licensed for your use, and costume fit or rig details can vary; test each exported look in Niko after importing it.

Open Niko through **Start Niko.bat** or the local address above. Do not double-click `client/index.html`; a `file:///` page cannot reach Niko's local chat server or animation files. The desktop launcher remains available through **Start Niko Desktop.bat**.

## Move and change her expression

After the avatar page loads, Niko breathes, shifts her weight, glances around, and picks from 36 short idle actions, including folded arms, clasped hands, facepalm, wink, side-eye, finger wag, laugh, clap, salute, shrug, coy poses, and bored slouching. She shuffles through the set before repeating an automatic action. She also turns to look around every so often, then faces forward again. In the browser viewer and desktop companion she takes an occasional short stroll; she pauses while speaking and while sitting. Her expressions blend the face shapes already present in this VRM, and change with her idle actions and replies. During replies, she adds small hand gestures that reflect her expression. Use the expression buttons at the lower left to choose Neutral, Happy, Sad, Angry, Surprise, or Relaxed. Her mouth animation follows changing vowel shapes, with a quiet-audio gate and quicker closures between sounds. These are procedural bone movements, not imported motion-capture clips, and do not require a stronger graphics card.

## Code help and files

Ask Niko for a Python, C++, HTML, or other code example in the desktop chat. Code replies stay in the chat instead of being read aloud; use **Copy code** to copy a fenced code block. To save her latest code answer, type `/save hello.py` with a filename you choose. **Code folder** opens `NikoWorkspace`, and `/files` lists its contents. Niko only saves files there when you explicitly ask, and she will not overwrite an existing file. This small workspace lets her help make programs without giving the chat access to every file on the PC.

## Put Niko on the desktop

1. Install Node.js LTS, then run **Setup Niko Desktop.bat** once. It downloads Electron and the desktop dependencies (about 150 MB).
2. Double-click **Start Niko Desktop.bat**. Niko appears without leaving a command window open: her transparent, always-on-top avatar is scaled to leave room around her head and feet and sits lower on screen. Her eyes follow the mouse and blink; her breathing, turns, gestures, and occasional short strolls continue. The avatar window lets clicks pass through by default.
3. A separate **Niko Chat** window opens at the lower left. Click **🎙 Talk**, speak, then click **■ Stop** to send a voice message; type and press **Send** for keyboard chat. Press **Ctrl+Alt+Shift+V** anywhere to start or stop voice chat. The first voice use may download and load the free local English recognizer, so it can take longer and needs internet once. Open **Extras** for Study Buddy, editable Memory, Mood and Activity modes, personality controls, Focus sessions, approved desktop shortcuts, routines, and mini-games. Focus sessions announce when focus and break time end, even with Extras closed. Enable any desktop shortcuts you want in Extras first; only Calculator, Notepad, browser tab, and volume actions are available. Study Buddy accepts pasted notes and text-based PDFs; scanned PDFs need OCR first. Extracted text is sent to whichever chat model is configured, so an online provider may receive it. The uploaded PDF itself is read locally in your browser. Drag the chat window's title bar to move it anywhere, resize it if needed, and it will remember its position. Press **Ctrl+Alt+Shift+C** to hide or restore it. Press **Ctrl+Alt+Shift+M** to enter move mode; she switches to a seated pose and becomes resizable. Drag Niko herself to place her over an app, use the **MOVE WINDOW** handle to reposition her, tap **− / +** to change her size, or drag a window edge or corner to resize her. Press **Ctrl+Alt+Shift+M** again to return to click-through mode. Her size, position, and seated/standing mode are remembered next time. **Ctrl+Alt+Shift+S** toggles sit/stand manually. If Niko disappears, **Ctrl+Alt+Shift+R** brings her back at the lower right and resets her saved avatar position. Her automatic pose deck rotates through 36 authored actions and doesn't repeat an automatic action until it has used the full set; she also turns to look around, takes short walks when standing, changes facial expression on her own, and picks reply gestures to match her mood. Type **/poses** to see the names; **/pose wink**, **/pose folded hands**, and **/pose turn around** are optional direct triggers. Clicking her head, upper body, or legs still makes her react; the expression table is hidden in desktop mode. **Open code folder** opens her safe code workspace. **Ctrl+Alt+Shift+H** hides/shows her; **Ctrl+Alt+Shift+Q** closes the desktop app.

### Add full-body animations

Niko loads `.vrma` clips listed in `client/animations/manifest.json`. The motion files used in this working copy are local and intentionally excluded from GitHub; a fresh checkout needs animation files that you have permission to use. The manifest shows example clip entries and idle-playback settings. Automatic clips start only while Niko is idle and quiet. If she begins speaking, the automatic clip fades out. To add a compatible clip, copy its `.vrma` file into `client/animations/`, add a manifest entry with a unique `id`, `label`, `file`, `mood`, and `auto` value, then restart Niko. Set `auto` to `true` for automatic idle playback or `false` for manual-only playback; the optional `autoWeight` changes how often a clip is selected. Use `/pose <id>` to play a clip directly. Keep each asset's terms with it and do not redistribute motion files unless its license allows that.

## Let Niko react to an app

In **Niko Chat**, click **↻** to refresh the window list, choose Discord, a browser, or another app, then press **Watch**. Watching starts off and stops when you press **Stop watching**; it resets to off whenever Niko restarts. While on, Niko captures only the chosen window and runs English OCR on the captured image every 15 seconds, then comments when its visible text changes. The capture, OCR, and AI reply stay on this PC; screenshots and recognized text remain in memory and are not saved or sent to an online AI. Screen text is not added to chat history. Niko can read visible text, but she cannot inspect hidden app data, click or control the app, or understand image/video content. Password and sign-in windows are filtered out. The first use downloads free English OCR language data and caches it on this PC. If a window cannot be captured or read, Watch turns off.

The chat is a separate movable window, and the desktop launcher keeps Niko's brain running quietly in the background. The ordinary **Start Niko.bat** browser mode still works as before.

## Start Niko when Windows signs in

This working PC has an optional sign-in shortcut named **Niko Companion.lnk**, which starts Niko quietly. A fresh GitHub checkout does not install a Windows startup shortcut automatically. To create or remove one, press **Win+R**, enter `shell:startup`, then add or remove a shortcut to **Start Niko Desktop.bat**.

## Memory

Niko keeps her chat transcript in `chat_history.json`, uses the latest 12 messages in each reply, and reads durable notes from `niko_memory.txt`. Start a message with `remember that ` (for example, `remember that I prefer English`) or `/remember ` to save a note. Type `/memory` to view saved notes or `/forget` to clear those notes. The full transcript is not cleared by `/forget`.

If her voice comes from the speakers but her mouth stays still, keep the avatar page open, click it once, then restart Niko and try again. The terminal should say `[viewer] lip-syncing Fish audio in the avatar page` when a reply is playing in sync. If the Fish voice is unavailable, Niko uses the browser's local English voice instead.

Replies run on the CPU, so they will be slower than a large paid online model. Niko is set to give shorter answers and Fish Audio is set to its lowest-latency mode. The Intel HD 630 does not need to do AI work. Fish speech needs internet and sends Niko's reply text to Fish Audio; the browser voice fallback is local. Voice input uses a microphone and local Faster-Whisper on the CPU. Your recording is transcribed on this PC and is not sent to an online speech service. Allow microphone access in the browser or Windows when prompted. If the computer still reports no microphone, connect a headset or enable one in Windows sound settings.

## New chat and companion controls

Open **Extras** in the desktop chat or browser companion to use these features:

- **Live replies:** text appears as the model generates it; Niko's voice starts once the complete answer is ready.
- **Find an old chat:** search saved messages from `chat_history.json`, then choose a result to put it into the message box. Search stays on this PC.
- **Apps Niko can open:** in the desktop chat, click **Browse…**, choose a Windows `.exe`, give it a short voice name such as `Discord`, then click **Add approved app**. Say **“open Discord”** to launch it. Remove it from the list to revoke permission. In a browser-only companion, paste the full `.exe` path instead of using Browse. Niko starts only the exact app you added, without accepting command text.
- **Wake word and hands-free follow-ups:** enable **Listen for “Niko”** in Extras. Say **“Niko”**, wait for her acknowledgment, then say your request within about 12 seconds. You can also say **“Niko, open Discord”** in one phrase. Turn on **Keep listening for follow-up messages for 45 seconds** to keep speaking naturally after each request; say **“stop listening”** or **“that's all”** to end that follow-up window. This uses local Faster-Whisper (`base.en`) on the CPU and keeps the microphone open while enabled. The first activation may download the model; the i5-10400 may get noticeably busy while it recognizes speech. The feature is off by default and the setting is remembered. Turn off **Listen for “Niko”** in Extras to close the listener.
- **Clipboard helper:** copy text, open Extras, then choose **Summarize copied text**. Or say/type **“summarize what I copied”**. Niko reads plain text from the Windows clipboard only when you ask, summarizes it with the local model, and does not add the copied text or answer to saved chat history.
- **Search one folder:** in Extras, choose one folder (or paste its full path in the browser companion) and click **Use this path**. Then search for words or request a summary. Voice and chat commands include **“search my folder for [words]”** and **“summarize my folder”**. Access is read-only and limited to the selected folder; she skips links, hidden folders, large files, and unsupported formats. Supported formats include common text/code files and DOCX. Folder text is sent only to the local model and is not saved in chat history.
- **Visible alert briefing:** in Niko Chat, select an app window and turn on **Watch**. After Niko has read some visible text, click **Brief alerts** or say **“brief visible alerts”**. She checks recent text visible in that selected window and summarizes notifications only when they are actually visible; snapshots stay in memory and are cleared when Watch stops. This does not read Windows notification center alerts in the background. That requires distributing Niko as a packaged Windows app with notification-listener permission and Windows user approval.
- **Ask about the watched window:** turn on **Watch**, wait until it reads some text, then type a question in **Ask about text or an error in the watched window…** and click **Ask about window**. It uses recent OCR from the selected window, explains visible errors or text, and runs through the local model without saving the source text or answer in chat history. You can also type a direct question such as **“explain this error”** while Watch is on.
- **Stop or interrupt voice:** click **Stop voice** in Niko Chat or **Stop** in the browser companion at any time. Sending a new chat message or starting a microphone recording also cuts off her current speech. With wake listening enabled, say **“Niko, stop”** during her speech; the local listener checks only for that stop phrase while she is talking. This short interrupt check uses extra CPU during playback.
- **Browser scene:** choose Moonlit garden, Sakura dusk, Deep ocean, Sunset glow, or Neon city, plus Soft, Warm, or Cool avatar lighting. The browser backdrop and lighting choices are remembered locally; lighting also affects the desktop avatar.
- **Music, video, and volume controls:** in Extras, leave **Allow media controls** on. You can type in chat or speak with Talk: **“pause youtube,” “play youtube,” “next video,” “skip this song,” “previous track,” “increase volume,”** or **“decrease volume.”** Commands ignore capitalization; short forms like **“pause yt,” “next,” “prev,” “louder,”** and **“quieter”** work too. Play and pause toggle current playback; volume changes one step at a time. With the wake word on, say **“Niko, pause youtube.”** The Extras buttons are optional shortcuts. Niko sends Windows' standard media keys to the active Windows media session, which is usually the browser tab playing youtube when it is the active media session. If another app owns that session, that app may respond instead; start playback in youtube once so Windows recognizes its media session.

The local wake listener pauses while Niko speaks to reduce the chance of her voice activating it. If Windows denies microphone access, allow it under **Settings → Privacy & security → Microphone** and restart Niko.

Niko now has a more consistent in-character personality: she carries emotional context between turns and has recurring tastes and opinions, rather than answering every message like a help desk. Those are roleplay traits, not evidence of human consciousness. She stays in character during ordinary chat, but answers honestly if you ask whether she is human or AI.

## Optional hosted chat

The default `llm_provider: auto` setting uses the local Qwen model unless `GROQ_API_KEY` is set in `.env`. To use Groq for hosted replies, create a key at https://console.groq.com/keys and put it after `GROQ_API_KEY=` in `.env`. Restart Niko; the terminal will say `Groq: openai/gpt-oss-20b` when it is active. Groq requires internet, and chat text is sent to that provider. Check its current plan, usage limits, and pricing before enabling it. Fish Audio, if configured, still generates the voice.

For a completely local setup, leave `GROQ_API_KEY` blank. Local answers are now capped at 64 tokens and use a shorter recent chat history to reduce CPU work.

Check your speech provider's current plan and terms before using or sharing generated audio, especially for commercial projects.

The first successful reply and later conversation history are saved in `chat_history.json`. Delete that file to clear the saved chat.
