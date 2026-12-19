# Changelog

All notable changes to Meeting Note-Taker.

## [2.6] - 2026-12-19

### Added
- **Back-to-back meetings.** If you press **Stop** while the call goes on, a popup asks
  "Record the next meeting?" about 45 seconds later. Before, the rest of the call was ignored.
- **⏭ Next meeting** button, in the main window and the compact recorder. It saves the
  current meeting and starts recording the next one straight away, with the same screen
  choice and the same auto-stop setting.
- **Settings → Audio & AI → Process earlier meetings during a recording** (off by default).

### Changed
- **The recording always comes first.** While a meeting is being recorded, the work left over
  from earlier meetings (finishing the transcript, naming speakers, writing AI notes, joining the
  screen video) waits, and carries on by itself when the recording stops. The offline AI is
  closed while it waits, which frees 1-3 GB of memory, and drops to the lowest CPU priority if
  a recording starts while it is busy.
- **Start is never blocked.** You can start a new recording at once, while the last one is
  still being saved.
- **"Who was speaking?"** for an earlier meeting is no longer shown during a recording (where
  it took the focus and could show up in a screen share). It is shown when the recording ends,
  and the 10 minutes to answer count from then.

## [2.5] - 2026-12-11

### Added
- **Full download with everything inside.** `MeetingNoteTaker-2.5-win64-full.zip` contains the
  offline AI model, the speech model and the speaker models. Extract it and start the app:
  nothing is downloaded or installed, so it also works on networks that block downloads.
- **Fast AI model for ordinary PCs.** Qwen3-1.7B (1.1 GB) writes notes about twice as fast as
  Qwen3-4B. **Automatic** (the default) uses 4B on PCs with 12+ CPU threads and 16 GB RAM, and
  1.7B on others. Choose in **Settings → Audio & AI → Offline AI model**.
- **Quiet after meetings.** **CPU use after a meeting: Quiet** (the default) gives the AI and
  speaker separation a few CPU cores at low priority in Windows efficiency mode, so the fan stays
  calm and the PC stays usable. Choose **Fast** to use all cores.
- **The AI model is offered on first start** (small ZIP only), downloaded in the background.
- **Import model file…** in Settings, for PCs without internet access: copy the model file from
  another PC or from IT. It is checked against its SHA-256 hash.

### Changed
- **Faster transcription without a GPU.** Auto-detect of languages no longer checks the language
  of every 15-second piece when it is sure (it checks every third piece, and right away when an
  unexpected script appears), and the CPU uses greedy decoding. Live transcription keeps up on
  slower laptops, so less is left to do after **Stop**.

### Fixed
- **No notes on PCs with a proxy.** When Windows had a proxy set (`HTTP_PROXY`, common on company
  PCs), requests to the built-in AI on 127.0.0.1 went to the proxy and the AI never answered.
  Local requests (offline AI and Ollama) now never use a proxy.
- **PCs with an NVIDIA card but without the GPU add-on** chose GPU mode, downloaded the large
  speech model and then fell back to the CPU. They now use the CPU and the small model directly.
- AI notes no longer contain "[BOOKMARK]" markers from the transcript.

## [2.4] - 2026-12-07

### Added
- **Built-in offline AI for notes.** Summary, decisions, action items and open questions are
  written on your PC by a small AI model (Qwen3-4B) that runs on the CPU. No internet, no
  account, nothing to install, and the transcript never leaves the PC. The model (about 2.5 GB)
  is downloaded once from Hugging Face, from **Settings → Audio & AI**, and checked with SHA-256.
  A 30-minute meeting takes about 1–3 minutes on a modern laptop.
- **Turn AI notes on or off** in **Settings → Audio & AI → AI meeting notes**, and choose the
  engine: built-in offline AI (default), Claude API, or Ollama.
- **✨ Write notes** on the Meetings page writes (or rewrites) the notes of any meeting.
- **Open in Claude…** on the Meetings page copies the prompt and opens claude.ai, only when you
  click it, after asking.
- **Popups when a call starts and ends.** When Teams, Zoom or another watched app starts a call,
  a popup asks **Start recording** or **Not this call**. When the call ends, it asks **Stop and
  write notes** or **Keep recording**; with no answer, it stops after 30 seconds. Choose
  **Ask me (popup)**, **Record automatically** or **Do nothing** on the Dashboard or in
  **Settings → General**.

### Fixed
- **A recording cut off by a crash can be finished.** If the app closes unexpectedly while
  recording, the audio is kept, and on the next start the app offers to write the transcript,
  notes and action items from it.
- **The screen recorder no longer keeps running after a crash or when you quit while recording.**
  The screen recorder and the offline AI now always stop together with the app.
- **Crashes now leave details.** A crash inside a native library (for example the GPU
  transcription) is written with its call stack to `meetings\crash.log`.
- **Calls were not detected on recent Windows 11 builds**, so recording never started or stopped
  by itself. Windows no longer updates the microphone privacy record the app read. Calls are now
  detected by asking the Windows audio system which programs are using a microphone. This works
  on every Windows 10/11 build and also recognises the new Teams.

### Changed
- A blank claude.ai page no longer opens when a recording stops. Without an AI engine, the
  transcript is saved and the notes can be written later with **✨ Write notes**.
- Long meetings are summarised in parts and then combined, so a long transcript still fits.

## [2.3] - 2026-12-02

### Added
- **Record several things at once.** Tick up to 4 sources in "What should be recorded?":
  whole screens, areas of a screen, and app windows.
- **Record a single app window** (Teams, PowerPoint, a browser…). The window is recorded even
  when other windows cover it, and it is followed when you move it. Uses built-in Windows
  functions only: nothing extra to install.
- **One combined video or separate videos.** With several sources, choose one video with the
  sources side by side (2 × 2 grid for 3–4), or a separate video for each source. Both have the
  call audio. Set the default in **Settings → Audio & AI**; the picker can change it each time.
- The picker shows the open windows with previews in a new **Windows** tab, and the chosen
  sources as removable chips. Double-click a screen or window to record only that.
- "Remember my choice" also remembers windows. They are found again in later meetings by app
  (and title), even after the app was restarted.

### Changed
- The picker no longer starts recording on a single click: tick the sources, then click
  **Start recording**. Clicking anything stops the 20-second countdown.
- **▶ Play video** asks which video to open when a meeting has more than one.
- Retention and "Delete audio" also remove the separate videos.

## [2.2] - 2026-11-23

### Added
- **Portable app.** `MeetingNoteTaker.exe` with the app logo replaces `Meeting Note-Taker.bat`.
  - Extract the ZIP and run it: no installation, no admin rights, no Python, no NVIDIA card needed.
  - Pin it to the taskbar or Start, or make a desktop shortcut, like any other program. The pinned icon and the window share one taskbar button.
- `Install GPU support (NVIDIA).bat`: an optional add-on that installs into the app folder.
- `build/build.ps1` builds the runtime, the exe and the release ZIP.

### Changed
- The Odia add-on now installs into the bundled runtime.
- Desktop, Start-menu and Startup shortcuts now point to `MeetingNoteTaker.exe`.

### Removed
- `Meeting Note-Taker.bat` and `Install.bat`. The first-start installation is no longer needed.

## [2.1] - 2026-11-21

### Added (repository release)
- README, user guide, installation guide, troubleshooting, screenshots, MIT license.

### Fixed
- Top bar no longer cuts off Pause/Stop on the default window size: Start and the record mode show when idle,
  Pause / Stop / Pin and the timer show while recording.
- "Choose screen / area…" no longer shows a huge countdown; the countdown also pauses correctly while selecting an area.
- Dashboard "Screen" row and Action items filter no longer overflow.
- Odia model download size shown correctly (about 2.5 GB).

### Added
- **Record mode, chosen per meeting**: the top bar (next to Start) and the Dashboard both have **Audio only / Audio + screen**.
  - With *Audio + screen*, a **"What should be recorded?"** window shows a live preview of every screen. Click a screen
    to record all of it, or **Select area…** and drag a rectangle (snip-style) to record just that part.
    Choose **Audio only this time** to skip the video for one call.
  - Audio starts at once; the video joins when you pick, and stays in sync. For auto-recorded calls the picker
    counts down 20 s and then uses your last choice.
  - Tick **Remember my choice** (or untick *Ask each time*) to always record the same screen or area.
    **Choose screen / area…** on the Dashboard changes it at any time.
  - The output is meeting_video.mp4 (screen + call audio, max 1920 px wide, 5 fps), opened from Meetings → **▶ Play video**.
    It works correctly on multi-monitor setups with mixed scaling. *Delete recordings* and data retention cover the video.
    The video captures everything in the chosen screen or area, including notifications.
- **Start with Windows** (Settings → Privacy & Compliance): opens the compact recorder when you sign in, so
  calls are auto-recorded without you remembering to start the app.
- **One launcher + logo shortcuts**, as described above.
- Fewer log lines: the audio driver's repeated "data discontinuity" warning is now logged once.

## [2.0] - 2026-11-21

**One professional main window** (`app.py`) replaces the small control box and pop-ups:

| Page | What it does |
|---|---|
| Dashboard | KPIs (meetings and time recorded in the last 30 days, open action items, storage), current session with meters, recent meetings, open actions |
| Live meeting | Live transcript and rolling AI key points, pin moments, send to Claude |
| Meetings | Search library, formatted notes and transcript preview, **Export (HTML → PDF)**, regenerate notes, re-run speakers, delete audio or meeting |
| Action items | Every action item from every meeting in one tracker: filter, tick off, open the source meeting, **Export CSV** |
| Voices | Saved voice profiles (biometric data): rename, merge, delete, or delete all |
| Settings | Everything from 1.x, plus a **Privacy & Compliance** tab |
| Audit log | Who recorded, exported or deleted what, and when |

**Enterprise features**
- **Outlook integration**: names the recording after the Outlook meeting happening now and offers the
  attendee names as suggestions in "Who was speaking?". Reads classic Outlook on this PC only.
- **Data retention**: automatically delete recordings after N days and/or whole meetings after M days
  (runs at start-up and every 6 hours). You confirm before a new limit is applied.
- **Audit log**: `meetings/audit.jsonl` (append-only) logs recordings, exports, deletions, setting changes,
  voice-profile changes and retention purges, with the Windows user name.
- **Action-item tracker**: parsed from each meeting's notes; done/open status is saved in `meeting.json`.
- **Print-ready export**: branded HTML notes (Ctrl+P → Save as PDF), escaped and script-free.
- **Compact recorder**: a small always-on-top bar (status, timer, level, pause, stop, pin). It can open
  automatically when a call starts.
- **Light and dark themes**, crisp text on high-DPI (150–200%) screens, and Fluent-style controls.
  No new packages: the UI is built on Tk/ttk only.

All V1.6.2 fixes are included: Odia language guard, merging of duplicate speakers, scrollable speaker
dialog, and the security fixes. V1.x settings are not shared: this folder has its own `meetings/` and
settings file.

## [1.6.2]
- **Odia written as Chinese/Korean/Hindi**: Whisper has no Odia model. Auto-detect is now limited to
  *Settings → Audio & AI → Auto-detect only these languages* (default `en, hi, or`). Uncertain windows go to
  IndicConformer (Odia); lines in a script no allowed language uses are re-done in Odia or marked
  "(unclear in recording)". **Run `Install Indic Languages (Odia).bat` once** – without it Odia cannot be transcribed.
  Choosing Odia with the engine set to "whisper" no longer crashes.
- **Same voice listed 20–30 times**: the clustering threshold went from 0.33 to 0.5 (larger = fewer speakers), and
  similar voices are merged afterwards. Voices with under 8 s of speech are folded into the closest voice, and
  *Max speakers when auto* (default 12) caps the list. An exact *Expected other speakers* number still wins.
- **Save button off-screen**: the "Who was speaking?" list now scrolls (mouse wheel), and Save/Skip are always visible.
  Enter = Save, Esc = Skip.
- Whisper "Thank you." hallucinations over silence are dropped.
- A recording is no longer deleted as "<15 s" when only the call-audio device failed.
- Security: the unofficial IndicConformer mirror (runs remote code) is used only with `INDIC_ASR_ALLOW_MIRROR=1`.
  Pin the model with `INDIC_ASR_REVISION=<commit>`. The single-instance socket no longer hangs on an idle connection.
