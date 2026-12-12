# User guide

[← Back to README](../README.md)

- [Recording a meeting](#recording-a-meeting)
- [Audio only or audio + screen](#audio-only-or-audio--screen)
- [Naming the speakers](#naming-the-speakers)
- [Meeting notes](#meeting-notes)
- [Meetings library](#meetings-library)
- [Action items](#action-items)
- [Live meeting](#live-meeting)
- [Settings](#settings)
- [Keyboard shortcuts](#keyboard-shortcuts)

---

## Recording a meeting

**Tell everyone in the call that you are recording.**

### Automatically

The app notices a call when one of the meeting apps ticked in **Settings → General → Watched meeting apps** starts using a microphone: Teams, Zoom, Webex, Slack, GoTo Meeting, RingCentral, Skype, and optionally browser meetings. Choose what happens in **When a call starts** on the Dashboard:

| Choice | Call starts | Call ends |
|---|---|---|
| **Ask me (popup)** (default) | About 3 seconds in, a popup in the bottom-right corner asks **Start recording** or **Not this call**. | About 8 seconds after the call ends, a popup asks **Stop and write notes** or **Keep recording**. With no answer it stops after 30 seconds. |
| **Record automatically** | Recording starts by itself. | Recording stops by itself. |
| **Do nothing** | Nothing; use **● Start**. | Nothing; use **■ Stop**. |

- **Not this call** skips only the current call; the next call asks again.
- If the call drops and comes back within a few seconds, the stop popup closes and the recording continues.
- If you start recording yourself during a call, you are still asked when the call ends.
- **Very short calls:** recordings under 15 seconds are discarded.

### Manually

Click **● Start** in the top bar. While recording, the top bar shows the timer and these buttons:

| Button | What it does |
|---|---|
| **❚❚ Pause / ▶ Resume** | Paused time is left out of the audio and the video. |
| **■ Stop** | Ends the recording and starts processing. |
| **★ Pin** | Bookmarks the current moment. It appears as ★ in the transcript. |
| **🎤 Mic on / 🔇 Mic off** | Records or skips your own microphone. |

<img src="images/topbar_recording.png" alt="Top bar while recording" width="900">

**Compact recorder** (sidebar) opens a small always-on-top bar with the status, timer, level, pause, stop and pin.

## Audio only or audio + screen

Choose the **record mode** next to **● Start**, or under **Record** on the Dashboard:

- **🎙 Audio only:** produces the transcript and notes.
- **🖥 Audio + screen:** also produces `meeting_video.mp4`, with the screen and the call audio in sync.

With **Audio + screen**, the audio starts at once and a **"What should be recorded?"** window opens.
Tick **up to 4 sources**, in any mix, then click **Start recording**:

<img src="images/screen_picker.png" alt="Screen picker: screens tab" width="800">

- **Screens tab:**
  - **Whole screen:** records the whole screen. Each screen shows a live preview with its real resolution.
  - **＋ Add area…:** drag a rectangle, like the Snipping Tool, to record only that part. The pixel size is shown while you drag. You can add several areas, also on the same screen.

    <img src="images/area_select.png" alt="Area selector" width="700">

- **Windows tab:** the open app windows with a preview. Click one to tick it.

  <img src="images/screen_picker_windows.png" alt="Screen picker: windows tab" width="800">

  - A window is recorded **even when other windows cover it**, and it is followed when you move or resize it.
  - Keep it open: while a window is **minimized**, the video repeats its last picture.
  - Some apps can't be recorded and come out black: DRM video, some protected apps, and apps running as administrator.
- **Double-click** a screen or window to record only that one, straight away.
- The chosen sources are shown at the bottom. Click **✕** to remove one.
- **Audio only this time:** skips the video for this call.
- **Remember my choice and don't ask again:** always records the same sources. Remembered windows are found again in later meetings by their app (for example Teams), even after it was restarted. Change it later with **Choose screen / area…** on the Dashboard, or tick **Ask which screen or area each time** again.

If nobody answers within 20 seconds, as with an auto-recorded call when you are away, the last choice is used. Clicking anything in the window stops the countdown.

### Several sources: one video or separate videos

With more than one source, choose how they are saved:

| Choice | Result |
|---|---|
| **One combined video (side by side)** | `meeting_video.mp4`: 2 sources side by side, 3–4 sources in a 2 × 2 grid. Easiest to watch back. |
| **Separate video for each** | `meeting_video_1_….mp4`, `meeting_video_2_….mp4`, … one per source, each at full sharpness. |

Every video has the call audio. Set the default in **Settings → Audio & AI → Several screens / windows**; the picker can change it for each call. **▶ Play video** on the Meetings page asks which video to open when there are several.

Video settings are in **Settings → Audio & AI**: the default screen, the frame rate (5 fps is plenty for slides) and the several-sources choice. Each video is at most 1920 px wide. Each extra source adds about 0.1–0.3 GB per hour and some CPU.

> The video captures everything in the chosen screens, areas and windows, including pop-up notifications. Windows marked "hide from screen sharing" are not captured.

## Naming the speakers

When **Separate and name other speakers after call** is on, the app finds the different voices after the call. A **"Who was speaking?"** dialog then lists each voice with a sample to play.

- **Name suggestions:** suggestions come from your saved voice profiles and, with Outlook integration, the meeting attendees.
- **Next time:** named voices are saved as profiles and recognised automatically in later meetings.
- **Same person listed twice:** give both voices the same name and they are merged.
- **Shortcuts:** **Enter** saves, **Esc** skips.

Manage profiles on the **Voices** page: rename, merge, delete, or **Delete ALL voice data**.

<img src="images/voices.png" alt="Voices page" width="800">

Voice profiles are biometric data. Keep a profile only with the person's consent.

## Meeting notes

After transcription, the notes are written with the selected **Notes template**:

| Template | Best for |
|---|---|
| Executive Minutes (Standard) | Most meetings: summary, decisions, discussion, action items, risks |
| One-on-One | 1:1s: updates, feedback, goals, follow-ups |
| Incident Handoff | Outages and on-call handovers |
| Technical Architecture | Design reviews and ADR-style decisions |

The notes are written by the AI chosen in **Settings → Audio & AI → AI meeting notes**. The default is the **built-in offline AI**: it runs on your PC, needs no internet and nothing to install, and takes about 1–3 minutes for a 30-minute meeting. The Full ZIP already contains its model. With the small ZIP, say yes when the app offers the model (1.1 GB) on first start, or click **Download** in the same section. **Offline AI model** chooses Fast (Qwen3-1.7B) or Best (Qwen3-4B), and **CPU use after a meeting** chooses Quiet (default, slower, cooler) or Fast.

- Untick **Write the summary, minutes and action items automatically** to keep only the transcript. Nothing opens when a recording stops.
- **✨ Write notes** on the Meetings page writes the notes of any meeting later, or again with another template.
- **Open in Claude…** copies the prompt to your clipboard and opens claude.ai, only when you click it.

To change a template or add your own, go to **Settings → Glossary & Templates**. Add names, product terms and acronyms to the **Glossary** so the transcription spells them correctly.

## Meetings library

<img src="images/meetings.png" alt="Meetings page" width="900">

- **Search:** searches titles, notes and transcripts.
- **Notes / Transcript tabs:** formatted previews. Pinned moments are shown with ★.
- **Export notes (HTML / PDF):** a clean, print-ready page. Press **Ctrl+P → Save as PDF**.
- **▶ Play video:** shown when the screen was recorded.
- **✨ Write notes** (again, or with another template), **Open in Claude…**, or **Re-run speakers**.
- **Delete recordings:** deletes the audio and video and keeps the notes. **Delete meeting** deletes everything.

The *Files* column shows **N** notes, **T** transcript, **A** audio and **V** screen video.

## Action items

<img src="images/action_items.png" alt="Action items" width="900">

Every row of the *Action items* table in every meeting's notes is collected here.

- **Show and search:** show **Open**, **Done** or **All** items, and type to search by action, owner or meeting.
- **Tick off:** double-click an item, or select it and click **✓ Mark done / open**.
- **Open meeting** jumps to the source meeting.
- **Export CSV** saves the list for Excel or Planner.

## Live meeting

Turn on **Settings → General → Enable live transcription & key points**. The **Live meeting** page then shows the transcript as people speak, plus rolling AI key points every few minutes. These come from Ollama on your PC or the Claude API.

## Settings

| Tab | Main options |
|---|---|
| **General** | Your name in transcripts, what to do when a call starts (ask / record / nothing), hide windows during screen sharing, live transcription, speaker separation, max speakers, watched apps |
| **Audio & AI** | Speaker and microphone devices, audio test, Whisper model, language or auto-detect languages, record mode, screen, area, frame rate, AI meeting notes (on/off, engine, offline AI model, CPU use after a meeting, download or import the model), Claude/Ollama model |
| **Privacy & Compliance** | Delete audio after N days, delete meetings after N days, audit log, Outlook integration, start with Windows |
| **Glossary & Templates** | Custom vocabulary, notes templates |

The **Audit log** page lists every recording, export, deletion and settings change, with the time and the Windows user.

## Keyboard shortcuts

| Keys | Action |
|---|---|
| **Ctrl+Shift+H** | Hide or show all Note-Taker windows (works anywhere in Windows) |
| **Enter / Esc** | Save / skip in "Who was speaking?"; use area / cancel in the area selector |
