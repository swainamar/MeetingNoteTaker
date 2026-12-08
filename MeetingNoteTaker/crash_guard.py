"""V2.4: what happens when the app dies unexpectedly.

- enable_crash_log(): a hard crash (e.g. inside a GPU library) now leaves the Python call stack of
  every thread in meetings\\crash.log, so the cause can be found.
- end_with_app(): helper programs (screen recorder, offline AI) are stopped by Windows when the app
  process ends for any reason, so nothing keeps recording or running in the background.
- unfinished_meetings() / repair_wav(): a recording cut off by a crash can be finished later.
"""
from __future__ import annotations

import ctypes
import datetime as dt
import faulthandler
import os
import struct
import subprocess
from pathlib import Path

CRASH_LOG = "crash.log"
_crash_file = None
_job = None


# ------------------------------------------------------------------ crash log
def enable_crash_log(out_dir: Path) -> str:
    """Write native crashes (abort, access violation) with all thread stacks to crash.log.
    Returns a note about the previous run if it crashed, else ""."""
    global _crash_file
    path = out_dir / CRASH_LOG
    note = ""
    try:
        if path.exists() and path.stat().st_size > 512 * 1024:      # keep it small
            path.replace(path.with_suffix(".old.log"))
        if path.exists():
            last = path.read_text(encoding="utf-8", errors="ignore").rsplit("=== Started", 1)[-1]
            if "Fatal Python error" in last or "Windows fatal exception" in last:
                note = f"The previous run ended with a crash; details are in {path}"
        _crash_file = open(path, "a", encoding="utf-8")             # kept open for faulthandler
        _crash_file.write(f"\n=== Started {dt.datetime.now():%Y-%m-%d %H:%M:%S} (pid {os.getpid()}) ===\n")
        _crash_file.flush()
        faulthandler.enable(file=_crash_file, all_threads=True)
    except OSError as e:
        print(f"Crash log not available: {e}")
    return note


# ------------------------------------------------------------------ child processes
class _ExtendedLimits(ctypes.Structure):
    _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64), ("PerJobUserTimeLimit", ctypes.c_int64),
                ("LimitFlags", ctypes.c_uint32), ("MinimumWorkingSetSize", ctypes.c_size_t),
                ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", ctypes.c_uint32),
                ("Affinity", ctypes.c_size_t), ("PriorityClass", ctypes.c_uint32),
                ("SchedulingClass", ctypes.c_uint32),
                ("IoInfo", ctypes.c_uint64 * 6),                     # IO_COUNTERS
                ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
                ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t)]


def _job_handle():
    """One job object for the app; Windows kills its processes when the app's handle closes."""
    global _job
    if _job is None:
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.CreateJobObjectW.restype = ctypes.c_void_p
        h = k32.CreateJobObjectW(None, None)
        if not h:
            _job = 0
            return 0
        info = _ExtendedLimits()
        info.LimitFlags = 0x2000                                     # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        ok = k32.SetInformationJobObject(ctypes.c_void_p(h), 9,      # JobObjectExtendedLimitInformation
                                         ctypes.byref(info), ctypes.sizeof(info))
        _job = h if ok else 0
    return _job


def end_with_app(proc: subprocess.Popen | None):
    """Make Windows stop this helper process when the app ends, even after a crash."""
    if os.name != "nt" or proc is None:
        return
    try:
        job = _job_handle()
        if job:
            k32 = ctypes.WinDLL("kernel32", use_last_error=True)
            k32.AssignProcessToJobObject(ctypes.c_void_p(job), ctypes.c_void_p(int(proc._handle)))
    except Exception as e:                                           # never block recording
        print(f"Could not tie helper process to the app: {e}")


# ------------------------------------------------------------------ unfinished recordings
AUDIO = ("audio_others.wav", "audio_me.wav")


def unfinished_meetings(out_dir: Path, busy: set[Path] = frozenset()) -> list[Path]:
    """Meetings whose recording never ended (the app closed unexpectedly) and were not dismissed."""
    import enterprise as ent
    found = []
    for folder in sorted(p for p in out_dir.iterdir() if p.is_dir()):
        if folder in busy or (folder / "notes.md").exists():
            continue
        if not any((folder / a).exists() and (folder / a).stat().st_size > 44 for a in AUDIO):
            continue
        meta = ent.read_meta(folder)
        if meta.get("started") and not meta.get("ended") and not meta.get("recover_skipped"):
            found.append(folder)
    return found


def repair_wav(path: Path) -> float:
    """Fix the size fields of a WAV left open by a crash. Returns its length in seconds."""
    if not path.exists():
        return 0.0
    with open(path, "r+b") as f:
        head = f.read(44)
        if len(head) < 44 or head[:4] != b"RIFF" or head[36:40] != b"data":
            return 0.0
        channels, rate = struct.unpack("<HI", head[22:28])
        align = struct.unpack("<H", head[32:34])[0] or 1
        size = path.stat().st_size
        data = (size - 44) // align * align
        f.seek(4)
        f.write(struct.pack("<I", 36 + data))
        f.seek(40)
        f.write(struct.pack("<I", data))
        if size > 44 + data:                                         # drop a half-written frame
            f.truncate(44 + data)
    return data / align / rate if rate else 0.0
