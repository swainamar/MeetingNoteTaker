# Troubleshooting & FAQ

[← Back to README](../README.md)

To see detailed messages, start `MeetingNoteTaker\Debug Meeting Note-Taker.bat`, which opens a console window. Or open `MeetingNoteTaker\meetings\notetaker.log`.

## Starting the app

**"Windows protected your PC"**
The exe is not code-signed. Click **More info → Run anyway**; you only need to do this once. Your company may block unsigned programs; if so, ask IT to allow `MeetingNoteTaker.exe`.

**"The MeetingNoteTaker folder must stay next to MeetingNoteTaker.exe"**
You started the exe from inside the ZIP, or moved it on its own. Extract the whole ZIP (**Extract All**) and start the exe from the extracted folder. To have it elsewhere, pin it or make a shortcut instead of moving it.

**"The bundled Python runtime is missing"**
`MeetingNoteTaker\runtime` was not extracted, or an antivirus removed files. Extract the ZIP again.

**"Could not load the Python runtime"**
Very rare on Windows 10/11. Install the *Microsoft Visual C++ Redistributable (x64)* from Microsoft, then try again.

**Two taskbar icons after pinning**
Pin `MeetingNoteTaker.exe` itself, or a shortcut to it, not an old shortcut to `pythonw.exe` from version 2.0 or earlier. Unpin the old one.

## Recording

**The call audio meter stays flat**
Go to **Settings → Audio & AI** and choose the speaker or headset you actually hear the call on. Then click **Start Audio Test**. Bluetooth headsets often have two devices ("Hands-free" and "Stereo"), so try the other one.

**No popup or automatic recording when a call starts**
Make sure **When a call starts** on the Dashboard is not **Do nothing**, and the meeting app is ticked under **Settings → General → Watched meeting apps**. For calls in a browser, tick **Browser meeting**. A call is noticed when the meeting app uses a microphone, so it is not noticed while the app has no microphone at all (for example, joined with audio off, or **Settings → Privacy & security → Microphone** is off for that app). The Dashboard shows "Call detected in …" while a call is noticed.

**The app closed by itself during a recording**
The audio recorded so far is kept. Start the app again: it offers to finish the recording (transcript, notes and action items from the saved audio). Choose **No** to keep only the audio files. Details of the crash are in `MeetingNoteTaker\meetings\crash.log`; please attach that file when you report the problem. If it happens during GPU transcription, set **Settings → Audio & AI → Compute device** to **cpu** as a workaround.

**A recording disappeared**
Recordings shorter than 15 seconds are discarded. Also check whether **Privacy & Compliance → retention** deleted older meetings. The **Audit log** shows every deletion.

## Transcription & languages

**Odia is written in Chinese, Korean or Hindi script**
Whisper has no Odia model. Install the Indic add-on (see [Installation → Odia](INSTALL.md#odia-and-other-indian-languages)), then set **Auto-detect only these languages** to include `or`, for example `en, hi, or`.

**"IndicConformer model is gated" / 401 error**
Accept the model terms on Hugging Face and set `HF_TOKEN`, or opt in to the pinned mirror with `INDIC_ASR_ALLOW_MIRROR=1`. Restart the app after `setx`.

**Transcription is slow**
On an NVIDIA PC, run `MeetingNoteTaker\Install GPU support (NVIDIA).bat` once. Without a GPU, choose a smaller Whisper model (**base** or **tiny**) in **Settings → Audio & AI**.

**Names or terms are misspelled**
Add them to **Settings → Glossary & Templates → Glossary**.

## Speakers

**The same person is listed many times**
Lower **Max speakers when auto** or enter the exact **Expected other speakers**. In "Who was speaking?", giving two voices the same name merges them.

**Everyone is merged into one speaker**
Enter the exact number of **Expected other speakers** for that meeting, then use **Meetings → Re-run speakers**.

## Screen recording

**"Screen recording needs FFmpeg"**
FFmpeg is part of the portable ZIP, so extract the ZIP again. Or install FFmpeg with:

```powershell
winget install --id Gyan.FFmpeg -e
```

**The wrong screen or a black video is recorded**
Use **Choose screen / area…** on the Dashboard and pick the screen from the previews. The previews come from the same capture method as the recording. A black video can happen with some remote desktop or virtual machine sessions, where Desktop Duplication isn't available.

**A recorded window is black or frozen**
- **Frozen:** the window was minimized. While minimized, the video repeats its last picture. Keep the window open; it can be behind other windows.
- **Black:** the app blocks capture (DRM video, some banking or password apps), or it runs as administrator. Record its screen or an area instead.
- **Missing:** the window was closed before the recording started. The other sources are still recorded, and a message names the missing one.

**The combined video is not created, only separate files**
If combining the sources fails (for example the disk is full), the app keeps each source as its own `meeting_video_N_….mp4` so nothing is lost. The reason is in `meetings\notetaker.log`.

**The video is out of sync**
The video starts when you choose the screen, and the offset is applied automatically. If it still drifts, lower the frame rate (5 fps) and check the CPU isn't at 100 %.

## Notes

**No notes were written**
- **AI notes are off:** turn on **Write the summary, minutes and action items automatically** in **Settings → Audio & AI → AI meeting notes**, then click **✨ Write notes** on the Meetings page.
- **Offline AI model not downloaded:** use the Full ZIP, or click **Download** in the same section (the download resumes if it is interrupted). On a network that blocks downloads, get the `.gguf` file from IT or another PC and click **Import model file…**.
- **Claude API chosen but no key:** set `ANTHROPIC_API_KEY`, or choose the built-in offline AI.
- **Action items tab is empty:** check the notes contain an *Action items* table. Then use **✨ Write notes** with the Executive Minutes template.

**Offline AI is slow**
It runs on the CPU. Choose **Settings → Audio & AI → Offline AI model → Fast** (Qwen3-1.7B, about twice as fast). **CPU use after a meeting → Fast** uses all cores and finishes sooner, but the fan gets louder. You can keep working meanwhile; the dashboard shows the progress.

**The fan is loud after a meeting**
Set **CPU use after a meeting** to **Quiet** (the default from 2.5). The AI and speaker separation then use a few cores at low priority in Windows efficiency mode. It takes a little longer.

## FAQ

**Does a bot join my meeting?**
No. The app records your PC's sound and microphone, like a voice recorder next to your PC.

**Does it work with Google Meet, Webex or phone calls through the PC?**
Yes. Anything you hear on the PC can be recorded. For calls in a browser, tick **Browser meeting**.

**Can I use it on macOS or Linux?**
Not currently. It uses Windows-only APIs for call detection, audio loopback and screen capture.

**Where is my data?**
In `MeetingNoteTaker\meetings\`, with one folder per meeting. Voice profiles are in `MeetingNoteTaker\voices\`. See [SECURITY.md](../SECURITY.md).
