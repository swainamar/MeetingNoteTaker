"""
Screen recording with FFmpeg.

  ScreenRecorder  - one screen, or an area of it, with FFmpeg's Desktop
                    Duplication grabber (ddagrab; works with mixed-DPI
                    multi-monitor setups). GPU-side capture.
  WindowRecorder  - one app window (V2.3), grabbed with PrintWindow so it is
                    recorded even when other windows cover it; frames are
                    piped to FFmpeg at a steady rate.
  MultiRecorder   - up to MAX_SOURCES screens / areas / windows at once (V2.3).
                    After the call they become either ONE combined video
                    (grid) or a SEPARATE video per source.

  - H.264 at 5 fps, at most 1920 px wide: roughly 100-300 MB per hour per
    source for typical slide / screen-share content.
  - Pause = close the current segment; Resume = start a new one, so the
    video stays in sync with the audio (which also skips paused time).
  - After the call the segments are joined and muxed with the call audio.
  - Windows hidden with "Hide from screen sharing" are not captured.

A target (what to record) is
    {"sources": [source, ...], "output": "combined" | "separate"}
with a source being
    {"kind": "screen", "monitor": int, "area": [x, y, w, h] fractions or None}
    {"kind": "window", "hwnd": int, "title": str, "exe": str}
The 2.1/2.2 form {"monitor": int, "area": ...} is still accepted.
"""

import ctypes
import os
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

import crash_guard

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
VIDEO_NAME = "meeting_video.mp4"
MAX_SOURCES = 4
OUTPUTS = ("combined", "separate")
CELL_W, CELL_H = 1280, 720              # one tile of the combined video


def find_ffmpeg() -> str | None:
    """FFmpeg from PATH (never the current folder), else the imageio-ffmpeg copy."""
    for d in os.environ.get("PATH", "").split(os.pathsep):
        d = d.strip('"')
        if not d or not os.path.isabs(d):
            continue
        exe = os.path.join(d, "ffmpeg.exe" if sys.platform == "win32" else "ffmpeg")
        if os.path.isfile(exe):
            return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def monitor_count() -> int:
    if sys.platform != "win32":
        return 1
    try:
        return max(1, ctypes.windll.user32.GetSystemMetrics(80))   # SM_CMONITORS
    except (AttributeError, OSError):
        return 1


# --------------------------------------------------------------------------- targets
def sources_of(target: dict | None) -> list[dict]:
    """The list of sources in a target (also converts the 2.1/2.2 form)."""
    if not target:
        return []
    if "sources" in target:
        return [s for s in target.get("sources") or [] if isinstance(s, dict)][:MAX_SOURCES]
    if "monitor" in target:
        return [{"kind": "screen", "monitor": int(target.get("monitor") or 0), "area": target.get("area")}]
    return []


def output_of(target: dict | None) -> str:
    o = (target or {}).get("output")
    return o if o in OUTPUTS else "combined"


def video_files(folder: Path) -> list[Path]:
    """All screen videos of a meeting: meeting_video.mp4 and/or meeting_video_N_*.mp4."""
    return sorted(folder.glob("meeting_video*.mp4"))


def _slug(text: str, n: int = 24) -> str:
    s = re.sub(r"[^A-Za-z0-9]+", "-", text or "").strip("-")
    return s[:n].strip("-") or "source"


def _close_proc(p: subprocess.Popen | None, quit_key: bool) -> str:
    """Stop an FFmpeg process cleanly; returns its error text."""
    if not p:
        return ""
    try:
        if p.poll() is None:
            if quit_key:
                p.stdin.write(b"q")            # FFmpeg finishes the file cleanly on 'q'
                p.stdin.flush()
            else:
                p.stdin.close()                # end of the raw frame stream
            p.wait(timeout=15)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        p.kill()
    try:
        return p.stderr.read().decode("utf-8", "ignore").strip() if p.stderr else ""
    except (OSError, ValueError):
        return ""


ENCODE = ["-c:v", "libx264", "-preset", "ultrafast", "-tune", "stillimage", "-crf", "30",
          "-pix_fmt", "yuv420p"]


# --------------------------------------------------------------------------- one source
class _Recorder:
    """Shared segment / pause / finalize logic of the single-source recorders."""
    quit_key = True

    def __init__(self, folder: Path, fps: int = 5, audio_t0: float | None = None, name: str = "screen",
                 label: str = ""):
        self.folder = folder
        self.audio_t0 = audio_t0
        self.offset = 0.0                      # seconds of audio before the first video frame
        self.fps = max(1, min(30, int(fps)))
        self.name, self.label = name, label
        self.ffmpeg = find_ffmpeg()
        self.segments: list[Path] = []
        self.proc: subprocess.Popen | None = None
        self.error = ""
        self._lock = threading.Lock()

    @property
    def available(self) -> bool:
        return bool(self.ffmpeg)

    def _cmd(self, out: Path) -> list[str]:
        raise NotImplementedError

    def _started(self):
        """Hook after FFmpeg started (WindowRecorder starts its frame pump)."""

    def _stopping(self):
        """Hook before FFmpeg is closed."""

    def start(self) -> bool:
        with self._lock:
            if not self.ffmpeg:
                self.error = "FFmpeg not found"
                return False
            if self.proc and self.proc.poll() is None:
                return True
            out = self.folder / f"{self.name}_{len(self.segments):02d}.mkv"
            if not self.segments and self.audio_t0 is not None:
                self.offset = max(0.0, time.monotonic() - self.audio_t0)
            try:
                cmd = self._cmd(out)
                # No -nostdin: stop() sends 'q' (or closes the pipe) so FFmpeg closes the file cleanly.
                self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                                             stderr=subprocess.PIPE, creationflags=NO_WINDOW)
                crash_guard.end_with_app(self.proc)      # V2.4: never keeps recording after a crash
            except OSError as e:
                self.error = str(e)
                self.proc = None
                return False
            self.segments.append(out)
            self._started()
            return True

    def _close(self):
        self._stopping()
        p, self.proc = self.proc, None
        err = _close_proc(p, self.quit_key)
        if err:
            self.error = err[-500:]
            print(f"Screen recorder ({self.name}): {self.error}")

    def pause(self):
        with self._lock:
            self._close()

    def resume(self):
        self.start()

    def stop(self):
        with self._lock:
            self._close()

    @property
    def running(self) -> bool:
        return bool(self.proc and self.proc.poll() is None)

    def good_segments(self) -> list[Path]:
        return [s for s in self.segments if s.exists() and s.stat().st_size > 0]

    def concat_list(self) -> Path | None:
        segs = self.good_segments()
        if not segs:
            return None
        lst = self.folder / f"{self.name}_segments.txt"
        lst.write_text("".join(f"file '{s.name}'\n" for s in segs), encoding="utf-8")
        return lst

    def cleanup(self):
        for s in self.segments:
            s.unlink(missing_ok=True)
        (self.folder / f"{self.name}_segments.txt").unlink(missing_ok=True)

    def finalize(self, out_name: str = VIDEO_NAME) -> Path | None:
        """Join segments and add the call audio -> out_name. Returns the path."""
        lst = self.concat_list()
        if not lst or not self.ffmpeg:
            return None
        audio = _audio_files(self.folder)
        out = self.folder / out_name
        cmd = [self.ffmpeg, "-hide_banner", "-loglevel", "error", "-y"]
        if self.offset > 0.05:                 # video started after the audio (screen picker)
            cmd += ["-itsoffset", f"{self.offset:.3f}"]
        cmd += ["-f", "concat", "-safe", "0", "-i", lst.name]
        for a in audio:
            cmd += ["-i", a.name]
        cmd += _audio_map(len(audio), first=1) + ["-map", "0:v", "-c:v", "copy"]
        if audio:
            cmd += ["-c:a", "aac", "-b:a", "96k"]
        cmd += ["-movflags", "+faststart", out.name]
        r = subprocess.run(cmd, cwd=str(self.folder), capture_output=True, creationflags=NO_WINDOW)
        if r.returncode != 0 or not out.exists():
            print("Video mux failed:", r.stderr.decode("utf-8", "ignore")[-500:])
            return None
        self.cleanup()
        return out


def _audio_files(folder: Path) -> list[Path]:
    return [a for a in (folder / "audio_others.wav", folder / "audio_me.wav") if a.exists()]


def _audio_map(n: int, first: int) -> list[str]:
    if n == 2:
        return ["-filter_complex",
                f"[{first}:a][{first + 1}:a]amix=inputs=2:duration=longest:normalize=0[a]", "-map", "[a]"]
    if n == 1:
        return ["-map", f"{first}:a"]
    return []


class ScreenRecorder(_Recorder):
    def __init__(self, folder: Path, monitor: int = 0, fps: int = 5, max_width: int = 1920,
                 area: list | None = None, audio_t0: float | None = None, name: str = "screen",
                 label: str = ""):
        """area = [x, y, w, h] as fractions of the screen (None = whole screen).
        audio_t0 = time.monotonic() when the audio started, to keep the video in sync."""
        super().__init__(folder, fps, audio_t0, name, label or f"Screen {int(monitor) + 1}")
        self.area = area if area and len(area) == 4 else None
        self.monitor = max(0, int(monitor))
        self.max_width = max_width

    def _cmd(self, out: Path) -> list[str]:
        crop = ""
        if self.area:
            x, y, w, h = (max(0.0, min(1.0, float(v))) for v in self.area)
            crop = (f"crop=w='trunc(iw*{w}/2)*2':h='trunc(ih*{h}/2)*2':"
                    f"x='trunc(iw*{x})':y='trunc(ih*{y})',")
        vf = (f"ddagrab=output_idx={self.monitor}:framerate={self.fps}:draw_mouse=1,"
              f"hwdownload,format=bgra,{crop}"
              f"scale='trunc(min({self.max_width},iw)/2)*2':-2,format=yuv420p")
        return [self.ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i", vf,
                *ENCODE, "-g", str(self.fps * 10), str(out)]


class WindowRecorder(_Recorder):
    """Records one window. Frames are written at a steady fps (repeating the last
    frame while the window is minimized or busy) so the video stays in sync."""
    quit_key = False

    def __init__(self, folder: Path, hwnd: int, fps: int = 5, max_width: int = 1920,
                 audio_t0: float | None = None, name: str = "window", label: str = ""):
        super().__init__(folder, fps, audio_t0, name, label or "Window")
        import window_capture
        self.wc = window_capture
        self.hwnd = int(hwnd)
        self.size = window_capture.output_size(self.hwnd, max_width, round(max_width * 9 / 16) * 2)
        self._stop = threading.Event()
        self._pump: threading.Thread | None = None
        self.frames = 0
        self.missed = 0

    def _cmd(self, out: Path) -> list[str]:
        w, h = self.size
        return [self.ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
                "-f", "rawvideo", "-pix_fmt", "bgr0", "-s", f"{w}x{h}", "-framerate", str(self.fps),
                "-i", "pipe:0", *ENCODE, "-g", str(self.fps * 10), str(out)]

    def _started(self):
        self._stop.clear()
        self._pump = threading.Thread(target=self._run, args=(self.proc,), daemon=True)
        self._pump.start()

    def _stopping(self):
        self._stop.set()
        if self._pump and self._pump is not threading.current_thread():
            self._pump.join(5)
        self._pump = None

    def _run(self, proc: subprocess.Popen):
        w, h = self.size
        black = bytes(w * h * 4)
        last = black
        try:
            grabber = self.wc.WindowGrabber(self.hwnd, w, h)
        except OSError as e:
            self.error = f"Window capture failed: {e}"
            grabber = None
        t0, n = time.monotonic(), 0
        try:
            while not self._stop.is_set():
                frame = grabber.grab() if grabber else None
                if frame is None:
                    self.missed += 1
                else:
                    last = frame
                # write as many frames as the clock says are due (catch up after a slow grab)
                due = int((time.monotonic() - t0) * self.fps) + 1
                while n < due:
                    proc.stdin.write(last)
                    n += 1
                self.frames = n
                self._stop.wait(max(0.0, t0 + n / self.fps - time.monotonic()))
        except (OSError, ValueError):
            pass                               # FFmpeg ended
        finally:
            if grabber:
                grabber.close()


# --------------------------------------------------------------------------- several sources
class MultiRecorder:
    """Several screens / areas / windows recorded together (same API as ScreenRecorder)."""

    def __init__(self, folder: Path, target: dict, fps: int = 5, audio_t0: float | None = None,
                 max_width: int = 1920):
        self.folder = folder
        self.output = output_of(target)
        self.sources = sources_of(target)
        self.ffmpeg = find_ffmpeg()
        self.recs: list[_Recorder] = []
        self.skipped: list[str] = []
        for k, src in enumerate(self.sources):
            name = f"src{k + 1}"
            if src.get("kind") == "window":
                label = src.get("title") or src.get("exe") or "Window"
                if not _window_alive(src.get("hwnd")):
                    self.skipped.append(label)
                    continue
                try:
                    rec = WindowRecorder(folder, src["hwnd"], fps, max_width, audio_t0, name, label)
                    # file names use the app name, not the window title (titles can hold private text)
                    rec.tag = Path(src.get("exe") or "window").stem
                    self.recs.append(rec)
                except (OSError, ImportError) as e:
                    self.skipped.append(f"{label} ({e})")
            else:
                self.recs.append(ScreenRecorder(folder, int(src.get("monitor") or 0), fps, max_width,
                                                src.get("area"), audio_t0, name,
                                                _screen_label(src)))
        self.error = ""

    @property
    def available(self) -> bool:
        return bool(self.ffmpeg)

    def _all(self, method: str):
        ts = [threading.Thread(target=getattr(r, method), daemon=True) for r in self.recs]
        for t in ts:
            t.start()
        for t in ts:
            t.join(30)

    def start(self) -> bool:
        if not self.ffmpeg:
            self.error = "FFmpeg not found"
            return False
        if not self.recs:
            self.error = "None of the chosen windows is open any more"
            return False
        ok = [r for r in self.recs if r.start()]
        failed = [r for r in self.recs if r not in ok]
        if failed:
            self.error = "; ".join(f"{r.label}: {r.error or 'did not start'}" for r in failed)
            for r in failed:
                r.stop()
            self.recs = ok
        return bool(ok)

    def pause(self):
        self._all("pause")

    def resume(self):
        self._all("resume")

    def stop(self):
        self._all("stop")
        errs = [f"{r.label}: {r.error}" for r in self.recs if r.error]
        if errs:
            self.error = "; ".join(errs)

    @property
    def running(self) -> bool:
        return any(r.running for r in self.recs)

    @property
    def offset(self) -> float:
        return min((r.offset for r in self.recs), default=0.0)

    def finalize(self) -> list[Path]:
        """-> the saved video files (one combined video, or one per source)."""
        recs = [r for r in self.recs if r.good_segments()]
        if not recs or not self.ffmpeg:
            return []
        if len(recs) == 1:
            out = recs[0].finalize(VIDEO_NAME)
            return [out] if out else []
        if self.output == "separate":
            return self._separate(recs)
        out = self._combine(recs)
        # if combining fails, keep the sources as separate videos rather than losing them
        return [out] if out else self._separate(recs)

    def _separate(self, recs: list[_Recorder]) -> list[Path]:
        outs = []
        for k, r in enumerate(recs, 1):
            out = r.finalize(f"meeting_video_{k}_{_slug(getattr(r, 'tag', '') or r.label)}.mp4")
            if out:
                outs.append(out)
        return outs

    def _combine(self, recs: list[_Recorder]) -> Path | None:
        """Grid of all sources in one video: 2 side by side, 3-4 as 2 x 2."""
        n = len(recs)
        lists = [r.concat_list() for r in recs]
        audio = _audio_files(self.folder)
        out = self.folder / VIDEO_NAME
        cmd = [self.ffmpeg, "-hide_banner", "-loglevel", "error", "-y"]
        for lst in lists:
            cmd += ["-f", "concat", "-safe", "0", "-i", lst.name]
        for a in audio:
            cmd += ["-i", a.name]
        fps = recs[0].fps
        parts, pos = [], []
        for k, r in enumerate(recs):
            parts.append(
                f"[{k}:v]setpts=PTS-STARTPTS,fps={fps},"
                f"scale={CELL_W}:{CELL_H}:force_original_aspect_ratio=decrease,"
                f"pad={CELL_W}:{CELL_H}:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1,"
                f"tpad=start_duration={r.offset:.3f}:color=black[v{k}]")
            pos.append(f"{(k % 2) * CELL_W}_{(k // 2) * CELL_H}")
        ins = "".join(f"[v{k}]" for k in range(n))
        parts.append(f"{ins}xstack=inputs={n}:layout={'|'.join(pos)}:fill=black,format=yuv420p[v]")
        if len(audio) == 2:
            parts.append(f"[{n}:a][{n + 1}:a]amix=inputs=2:duration=longest:normalize=0[a]")
        cmd += ["-filter_complex", ";".join(parts), "-map", "[v]"]
        if len(audio) == 2:
            cmd += ["-map", "[a]"]
        elif len(audio) == 1:
            cmd += ["-map", f"{n}:a"]
        cmd += [*ENCODE, "-r", str(fps), "-g", str(fps * 10)]
        if audio:
            cmd += ["-c:a", "aac", "-b:a", "96k"]
        cmd += ["-movflags", "+faststart", out.name]
        r = subprocess.run(cmd, cwd=str(self.folder), capture_output=True, creationflags=NO_WINDOW)
        if r.returncode != 0 or not out.exists():
            print("Combining videos failed:", r.stderr.decode("utf-8", "ignore")[-800:])
            out.unlink(missing_ok=True)
            return None
        for rec in recs:
            rec.cleanup()
        return out


def _window_alive(hwnd) -> bool:
    try:
        import window_capture
        return window_capture.is_alive(int(hwnd or 0))
    except (ImportError, OSError, ValueError):
        return False


def _screen_label(src: dict) -> str:
    m = int(src.get("monitor") or 0)
    return f"Screen {m + 1}" + (" area" if src.get("area") else "")
