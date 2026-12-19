"""V2.6: the recording always comes first.

While a meeting is being recorded, the work left over from earlier meetings (finishing their
transcript, naming speakers, writing AI notes, joining the screen video) waits. It carries on
by itself when the recording stops. Helper programs that are already busy (the offline AI)
drop to the lowest CPU priority instead, so they only use CPU time nothing else wants.

Setting "process_during_meetings" (off by default) lets that work continue during a
recording, at the lowest priority.
"""
from __future__ import annotations

import ctypes
import os
import threading
import time

_recording = threading.Event()          # set while a recording runs
_allow = False                          # process earlier meetings during a recording
_lock = threading.Lock()
_procs: dict[int, int] = {}             # pid -> priority class to restore after the recording

IDLE = 0x40                             # IDLE_PRIORITY_CLASS
BELOW_NORMAL = 0x4000                   # BELOW_NORMAL_PRIORITY_CLASS


def _set_priority(pid: int, cls: int):
    if os.name != "nt":
        return
    try:
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.OpenProcess.restype = ctypes.c_void_p
        h = k32.OpenProcess(0x0200, False, pid)            # PROCESS_SET_INFORMATION
        if h:
            k32.SetPriorityClass(ctypes.c_void_p(h), cls)
            k32.CloseHandle(ctypes.c_void_p(h))
    except Exception as e:
        print(f"Could not change the priority of process {pid}: {e}")


def set_recording(on: bool):
    """Called by the window whenever a recording starts or stops."""
    if on == _recording.is_set():
        return
    if on:
        _recording.set()
    else:
        _recording.clear()
    with _lock:
        items = list(_procs.items())
    for pid, normal in items:
        _set_priority(pid, IDLE if on else normal)


def recording() -> bool:
    return _recording.is_set()


def set_allow_during_meetings(on: bool):
    global _allow
    _allow = bool(on)


def must_wait() -> bool:
    return _recording.is_set() and not _allow


def wait_turn(cancel: threading.Event | None = None, on_wait=None) -> bool:
    """Block while a recording runs (unless processing during meetings is allowed).
    on_wait() is called once when waiting starts. Returns True if it had to wait."""
    if not must_wait():
        return False
    if on_wait:
        try:
            on_wait()
        except Exception:
            pass
    while must_wait():
        if cancel is not None and cancel.is_set():
            break
        time.sleep(1.0)
    return True


def register(proc, normal: int = BELOW_NORMAL):
    """A helper program of background work: lowest priority while a recording runs."""
    if proc is None:
        return
    with _lock:
        _procs[proc.pid] = normal
    if _recording.is_set():
        _set_priority(proc.pid, IDLE)


def unregister(proc):
    if proc is None:
        return
    with _lock:
        _procs.pop(proc.pid, None)
