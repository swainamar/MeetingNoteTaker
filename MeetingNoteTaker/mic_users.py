"""
mic_users.py - which programs are using a microphone right now (V2.4)
=====================================================================
Asks the Windows audio system (Core Audio / WASAPI) for the active capture sessions on every
microphone, and returns the programs that own them. This works on every Windows 10/11 build,
needs no admin rights and no extra packages: plain COM calls through ctypes.

(The "microphone privacy" registry key used before V2.4 is no longer kept up to date by recent
Windows 11 builds, so calls were not detected.)

Meeting apps often hand audio to a helper process (new Teams uses msedgewebview2.exe, browsers
use a utility process), so the names of the parent processes are returned too.
"""
from __future__ import annotations

import ctypes
import os
from ctypes import wintypes

_ole = ctypes.OleDLL("ole32")
_k32 = ctypes.WinDLL("kernel32", use_last_error=True)

CLSCTX_ALL = 0x17
COINIT_APARTMENTTHREADED = 0x2
E_CAPTURE, DEVICE_STATE_ACTIVE, SESSION_ACTIVE = 1, 1, 1


class GUID(ctypes.Structure):
    _fields_ = [("d1", wintypes.DWORD), ("d2", wintypes.WORD), ("d3", wintypes.WORD),
                ("d4", ctypes.c_ubyte * 8)]

    def __init__(self, text: str):
        super().__init__()
        _ole.CLSIDFromString(wintypes.LPCWSTR("{" + text + "}"), ctypes.byref(self))


CLSID_MMDeviceEnumerator = GUID("BCDE0395-E52F-467C-8E3D-C4579291692E")
IID_IMMDeviceEnumerator = GUID("A95664D2-9614-4F35-A746-DE8DB63617E6")
IID_IAudioSessionManager2 = GUID("77AA99A0-1BD6-484F-8BC7-2C654C9A9B6F")
IID_IAudioSessionControl2 = GUID("BFB7FF88-7239-4FC9-8FA2-07C950BE9C6D")

HRESULT = ctypes.c_long


def _call(obj: ctypes.c_void_p, index: int, *args, argtypes=()):
    """Call method number `index` of the COM interface `obj`."""
    vtbl = ctypes.cast(obj, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p)))[0]
    fn = ctypes.WINFUNCTYPE(HRESULT, ctypes.c_void_p, *argtypes)(vtbl[index])
    hr = fn(obj, *args)
    if hr < 0:
        raise OSError(f"COM call {index} failed (0x{hr & 0xFFFFFFFF:08X})")
    return hr


def _release(obj):
    if obj and obj.value:
        vtbl = ctypes.cast(obj, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p)))[0]
        ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(vtbl[2])(obj)


_P = ctypes.POINTER(ctypes.c_void_p)


def _active_capture_pids() -> set[int]:
    try:
        _ole.CoInitializeEx(None, COINIT_APARTMENTTHREADED)
    except OSError:
        pass                                     # already initialised in another mode: fine
    pids: set[int] = set()
    enum, coll = ctypes.c_void_p(), ctypes.c_void_p()
    _ole.CoCreateInstance(ctypes.byref(CLSID_MMDeviceEnumerator), None, CLSCTX_ALL,
                          ctypes.byref(IID_IMMDeviceEnumerator), ctypes.byref(enum))
    try:
        _call(enum, 3, E_CAPTURE, DEVICE_STATE_ACTIVE, ctypes.byref(coll),
              argtypes=(ctypes.c_int, wintypes.DWORD, _P))          # EnumAudioEndpoints
        count = wintypes.UINT()
        _call(coll, 3, ctypes.byref(count), argtypes=(ctypes.POINTER(wintypes.UINT),))
        for i in range(count.value):
            dev, mgr, sess_enum = ctypes.c_void_p(), ctypes.c_void_p(), ctypes.c_void_p()
            try:
                _call(coll, 4, i, ctypes.byref(dev), argtypes=(wintypes.UINT, _P))
                _call(dev, 3, ctypes.byref(IID_IAudioSessionManager2), CLSCTX_ALL, None,
                      ctypes.byref(mgr), argtypes=(ctypes.c_void_p, wintypes.DWORD,
                                                   ctypes.c_void_p, _P))      # Activate
                _call(mgr, 5, ctypes.byref(sess_enum), argtypes=(_P,))       # GetSessionEnumerator
                n = ctypes.c_int()
                _call(sess_enum, 3, ctypes.byref(n), argtypes=(ctypes.POINTER(ctypes.c_int),))
                for j in range(n.value):
                    ctl, ctl2 = ctypes.c_void_p(), ctypes.c_void_p()
                    try:
                        _call(sess_enum, 4, j, ctypes.byref(ctl), argtypes=(ctypes.c_int, _P))
                        state = ctypes.c_int()
                        _call(ctl, 3, ctypes.byref(state), argtypes=(ctypes.POINTER(ctypes.c_int),))
                        if state.value != SESSION_ACTIVE:
                            continue
                        _call(ctl, 0, ctypes.byref(IID_IAudioSessionControl2), ctypes.byref(ctl2),
                              argtypes=(ctypes.c_void_p, _P))                # QueryInterface
                        pid = wintypes.DWORD()
                        _call(ctl2, 14, ctypes.byref(pid), argtypes=(ctypes.POINTER(wintypes.DWORD),))
                        if pid.value:
                            pids.add(pid.value)
                    except OSError:
                        pass
                    finally:
                        _release(ctl2)
                        _release(ctl)
            except OSError:
                pass
            finally:
                _release(sess_enum)
                _release(mgr)
                _release(dev)
    finally:
        _release(coll)
        _release(enum)
    return pids


# ---------------------------------------------------------------- process names
class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD),
                ("th32ProcessID", wintypes.DWORD), ("th32DefaultHeapID", ctypes.c_size_t),
                ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD),
                ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", ctypes.c_long),
                ("dwFlags", wintypes.DWORD), ("szExeFile", wintypes.WCHAR * 260)]


_k32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
_k32.CreateToolhelp32Snapshot.argtypes = (wintypes.DWORD, wintypes.DWORD)
_k32.Process32FirstW.argtypes = _k32.Process32NextW.argtypes = (wintypes.HANDLE,
                                                                 ctypes.POINTER(PROCESSENTRY32W))
_k32.CloseHandle.argtypes = (wintypes.HANDLE,)


def _process_table() -> dict[int, tuple[str, int]]:
    """{pid: (exe name, parent pid)} for every process."""
    table = {}
    snap = _k32.CreateToolhelp32Snapshot(0x2, 0)              # TH32CS_SNAPPROCESS
    if not snap or snap == wintypes.HANDLE(-1).value:
        return table
    try:
        e = PROCESSENTRY32W()
        e.dwSize = ctypes.sizeof(e)
        ok = _k32.Process32FirstW(snap, ctypes.byref(e))
        while ok:
            table[e.th32ProcessID] = (e.szExeFile, e.th32ParentProcessID)
            ok = _k32.Process32NextW(snap, ctypes.byref(e))
    finally:
        _k32.CloseHandle(snap)
    return table


def mic_users() -> list[list[str]] | None:
    """For each program with a live microphone stream: [exe, parent exe, grandparent exe, ...]
    (lower case, at most 4 levels). Our own process is left out. None if Windows could not be
    asked (then the caller can fall back to another method)."""
    try:
        pids = _active_capture_pids()
    except OSError:
        return None
    if not pids:
        return []
    table = _process_table()
    me = os.getpid()
    out = []
    for pid in pids:
        if pid == me:
            continue
        chain, cur, seen = [], pid, set()
        while cur in table and cur not in seen and len(chain) < 4:
            seen.add(cur)
            name, parent = table[cur]
            chain.append(name.lower())
            cur = parent
        if chain:
            out.append(chain)
    return out


if __name__ == "__main__":
    import time
    for _ in range(int(os.environ.get("MNT_MIC_WATCH_S", "1"))):
        print(mic_users() or "No program is using a microphone.")
        time.sleep(1)
