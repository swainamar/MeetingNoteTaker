<div align="center">

<img src="MeetingNoteTaker/assets/logo.png" alt="Meeting Note-Taker logo" width="96">

# Meeting Note-Taker

**Record any Windows call, get a transcript with speaker names, and turn it into meeting notes and action items, with transcription done on your own PC.**

[![Platform](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-0078D4?logo=windows)](#requirements)
[![Python](https://img.shields.io/badge/python-3.11-3776AB?logo=python&logoColor=white)](https://www.python.org/downloads/windows/)
[![Version](https://img.shields.io/badge/version-2.3-2563EB)](CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

[Quick start](#quick-start) · [Features](#features) · [User guide](docs/USER_GUIDE.md) · [Troubleshooting](docs/TROUBLESHOOTING.md) · [Changelog](CHANGELOG.md)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/dashboard_dark.png">
  <img src="docs/images/dashboard.png" alt="Meeting Note-Taker dashboard" width="900">
</picture>

</div>

---

## Why Meeting Note-Taker?

- **Works with every meeting app.** It records the PC's sound and your microphone, so Teams, Zoom, Webex, Slack, Google Meet in a browser and any other call app all work. No bot joins the call.
- **Transcription stays on your PC.** It uses [faster-whisper](https://github.com/SYSTRAN/faster-whisper) and, for Odia and other Indian languages, [AI4Bharat IndicConformer](https://huggingface.co/ai4bharat). Audio is never uploaded.
- **Names the speakers.** Voices are separated with [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx). You name each voice once and later meetings recognise it.
- **Writes the notes for you, offline.** A built-in AI ([Qwen3-1.7B](https://huggingface.co/unsloth/Qwen3-1.7B-GGUF) or [Qwen3-4B](https://huggingface.co/Qwen/Qwen3-4B-GGUF) via [llama.cpp](https://github.com/ggml-org/llama.cpp)) runs on the CPU and writes a summary, decisions, risks and an action-item table. No internet, no account, nothing to install. The Claude API or a local [Ollama](https://ollama.com) model can be used instead, and AI notes can be turned off.

## Features

| | |
|---|---|
| 🎙 **Call detection** | When Teams, Zoom or another watched app starts a call, a popup asks whether to record; when the call ends, it asks whether to stop. Or let it record automatically. |
| 🖥 **Audio + screen** | Optional screen recording in sync with the audio: whole screens, selected areas and app windows, up to 4 at once, as one combined video or a separate video each. |
| 🗣 **Speaker names** | Separates the voices and asks "Who was speaking?" once. Saved voice profiles name people automatically next time. |
| 🌏 **Indian languages** | Odia and 21 more Indian languages through IndicConformer. A language guard stops Whisper from writing Odia speech in Chinese or Korean script. |
| 📝 **Notes templates** | Executive minutes, 1:1, incident handoff and technical architecture. You can also write your own. |
| ✅ **Action-item tracker** | Collects every action item from every meeting in one list that you can filter, tick off, or export to CSV. |
| 🔎 **Meeting library** | Search titles, notes and transcripts. Export notes to HTML or PDF, play the video, or delete recordings. |
| 📅 **Outlook integration** | Names the recording after the current Outlook meeting and suggests the attendees as speaker names. |
| 🔒 **Privacy & compliance** | Automatic deletion of old recordings, an append-only audit log, a hide-from-screen-share option, and a deliberately limited clipboard. |
| 🌗 **Modern UI** | Light and dark themes, sharp on 150–200 % scaled screens, and a compact always-on-top recorder. |

## Screenshots

| Meetings: notes and transcript | Action items across all meetings |
|---|---|
| <img src="docs/images/meetings.png" alt="Meetings page"> | <img src="docs/images/action_items.png" alt="Action items page"> |
| **Choose screens and areas** (multi-monitor) | **Or pick app windows** (up to 4 sources) |
| <img src="docs/images/screen_picker.png" alt="Screen picker"> | <img src="docs/images/screen_picker_windows.png" alt="Window picker"> |
| **Saved voice profiles** | **Settings** |
| <img src="docs/images/voices.png" alt="Voices page"> | <img src="docs/images/settings.png" alt="Settings page"> |

> All screenshots use made-up demo data.

## Quick start

**Portable: no installation, no admin rights, no Python, no NVIDIA card needed.**

1. **Download** from **[Releases](https://github.com/swainamar/MeetingNoteTaker/releases/latest)**:
   - `MeetingNoteTaker-2.5-win64-full.zip` (about 1.8 GB): **everything inside**. Nothing is downloaded later, so it also works on networks that block downloads. Recommended.
   - `MeetingNoteTaker-2.5-win64.zip` (about 190 MB): downloads the speech model and the AI model (1.1 GB) on first use.
2. **Extract it** to a folder of your own, for example `Documents\Meeting Note-Taker`. Right-click the ZIP and choose **Extract All**.
3. **Double-click `MeetingNoteTaker.exe`.**
4. **Keep it handy.** Right-click `MeetingNoteTaker.exe` and choose **Pin to taskbar** or **Pin to Start**. For a desktop icon, choose **Show more options → Send to → Desktop (create shortcut)**. Once pinned, it works like Word or Excel.

With the small ZIP, the app downloads the speech model (about 480 MB) and offers the AI model (1.1 GB) on first use, then works offline. If Windows shows *"Windows protected your PC"*, click **More info → Run anyway**. The app is not code-signed.

The [Installation guide](docs/INSTALL.md) covers GPU acceleration, Odia/Indian languages, AI notes and running from source.

## Requirements

| | Minimum | Recommended |
|---|---|---|
| OS | Windows 10 (64-bit) | Windows 11 |
| Admin rights | Not needed | — |
| Python | Not needed (bundled) | — |
| RAM | 8 GB | 16 GB |
| GPU | Not needed (runs on the CPU) | NVIDIA GPU with the free *GPU support* add-on, for faster transcription |
| Disk | ~2.2 GB (app ~530 MB + speech model ~480 MB + offline AI model 1.1 GB); +2.5 GB for the optional larger AI model | +5 GB for Odia/Indian languages, plus recordings: audio ~230 MB/hour, video ~100–300 MB/hour |

## How it works

```mermaid
flowchart LR
    A[Call app<br/>Teams · Zoom · …] -->|PC sound| R[Recorder]
    M[Your microphone] --> R
    S[Screen or area] -.->|optional| V[FFmpeg<br/>screen capture]
    R --> T[Transcription<br/>Whisper / IndicConformer]
    T --> D[Speaker separation<br/>sherpa-onnx]
    D --> N[Notes<br/>built-in offline AI · Claude API · Ollama]
    N --> L[(Meeting library<br/>notes · transcript · actions)]
    V --> L
```

Each meeting is saved in its own folder under `MeetingNoteTaker/meetings/`, containing `notes.md`, `transcript.md`, the audio, `meeting.json`, and `meeting_video.mp4` if the screen was recorded.

## Documentation

- [Installation guide](docs/INSTALL.md)
- [User guide](docs/USER_GUIDE.md): recording, screen recording, speakers, notes, action items and settings
- [Troubleshooting & FAQ](docs/TROUBLESHOOTING.md)
- [Privacy & security](SECURITY.md)
- [Changelog](CHANGELOG.md)
- [Contributing](CONTRIBUTING.md)

## Privacy

Recording people can require their consent. **Always tell participants that you are recording.** Recordings, transcripts and voice profiles stay on your PC, unencrypted, so keep the folder on a BitLocker-encrypted drive. The built-in offline AI writes the notes on the PC. Meeting text is sent to an AI service only if you choose the Claude API or click **Open in Claude…** yourself. See [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE). The third-party models and libraries keep their own licenses; see [Acknowledgements](docs/INSTALL.md#acknowledgements).
