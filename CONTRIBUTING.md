# Contributing

Thanks for helping improve Meeting Note-Taker!

## Reporting bugs and ideas

- **Bug:** open an issue with the **Bug report** template. Include the version (window title), your Windows version, and the relevant lines from `MeetingNoteTaker\meetings\notetaker.log`.
- **Idea:** use the **Feature request** template.
- **Security problem:** follow [SECURITY.md](SECURITY.md) instead of opening an issue.

**Never attach recordings, transcripts, voice profiles or the audit log** to an issue. They contain other people's personal data.

## Development setup

You need Python 3.11 (64-bit).

```powershell
git clone https://github.com/swainamar/MeetingNoteTaker.git
```
```powershell
cd MeetingNoteTaker
```
```powershell
powershell -ExecutionPolicy Bypass -File build\build.ps1
```

This builds the portable app in place: the `MeetingNoteTaker\runtime` folder and `MeetingNoteTaker.exe`. Then:
- **Run the app:** start `MeetingNoteTaker.exe`.
- **See its messages:** use `MeetingNoteTaker\Debug Meeting Note-Taker.bat`, which runs it with a console window.
- **Make the release ZIP:** run `build\build.ps1 -Package`. It creates `dist\MeetingNoteTaker-<version>-win64.zip`.

## Project layout

| File | Purpose |
|---|---|
| `app.py` | Main window: sidebar pages, recording control, screen-recording flow |
| `teams_autorecorder.py` | Call detection, audio capture, post-call processing |
| `meeting_notes.py` / `live_notes.py` | Transcription and notes (batch / live) |
| `local_ai.py` | Built-in offline AI: model download, llama.cpp server, chunked notes |
| `crash_guard.py` | Crash log (faulthandler), helper processes that end with the app, finishing recordings cut off by a crash |
| `mic_users.py` | Which programs are using a microphone (Windows Core Audio, plain ctypes), for call detection |
| `lang_guard.py` / `indic_asr.py` | Language guard and IndicConformer (Odia) |
| `speakers.py` | Speaker separation, merging, voice profiles, "Who was speaking?" |
| `screen_rec.py` / `screen_picker.py` | FFmpeg screen recording (several sources, combined or separate videos), screen/area/window picker |
| `window_capture.py` | Window list, previews and capture with plain Win32 calls (PrintWindow) |
| `enterprise.py` | Meeting metadata, retention, action items, export, audit log, Outlook |
| `ui_dialogs.py` / `theme.py` | Settings and Meetings pages, styling and high-DPI |
| `settings.py` | Defaults, settings file, Windows helpers |
| `build/launcher.cs` / `build/build.ps1` | `MeetingNoteTaker.exe` (runs the bundled Python in-process) and the portable build |

## Pull requests

1. Create a branch from `main`.
2. Keep changes focused. Match the existing style: plain Tk/ttk and no new UI frameworks.
3. Pin any new dependency to an exact version in `requirements.txt` and check it:
   ```powershell
   pip-audit -r MeetingNoteTaker/requirements.txt
   ```
4. Test on Windows 10 or 11, ideally at 100 % and 200 % display scaling.
5. Update `CHANGELOG.md` and the docs if behaviour changes. Use demo data only in screenshots.
