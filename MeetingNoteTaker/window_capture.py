"""
Window capture (V2.3) with plain Win32 calls - no extra packages.

  list_windows()   - the normal app windows on the desktop (title, exe, size).
  thumbnail()      - a small PNG preview of one window for the picker.
  WindowGrabber    - grabs one window into a fixed-size BGRA frame with
                     PrintWindow(PW_RENDERFULLCONTENT). That works while the
                     window is covered by other windows, for classic and
                     GPU-drawn apps (Chrome, Edge, Teams, Office...).

Limits: a minimized window has no picture (the last frame is repeated);
DRM video and some protected apps come out black; apps running as
administrator can't be captured from a normal (non-admin) app.

All calls switch the current thread to per-monitor DPI awareness, so sizes
are real pixels on mixed-DPI multi-monitor setups.
"""

import base64
import ctypes
import os
import struct
import sys
import zlib
from ctypes import wintypes

if sys.platform != "win32":                         # pragma: no cover
    raise ImportError("window_capture is Windows-only")

user32 = ctypes.WinDLL("user32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
try:
    dwmapi = ctypes.WinDLL("dwmapi")
except OSError:                                     # pragma: no cover
    dwmapi = None

HWND, HDC, HBITMAP, HGDIOBJ = wintypes.HWND, wintypes.HDC, wintypes.HBITMAP, wintypes.HGDIOBJ
WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, HWND, wintypes.LPARAM)

GWL_EXSTYLE = -20
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_NOACTIVATE = 0x08000000
GW_OWNER = 4
DWMWA_EXTENDED_FRAME_BOUNDS = 9
DWMWA_CLOAKED = 14
PW_RENDERFULLCONTENT = 0x2
SRCCOPY = 0x00CC0020
BLACKNESS = 0x00000042
HALFTONE = 4
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
DPI_PER_MONITOR_V2 = ctypes.c_void_p(-4)


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG),
                ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD),
                ("biCompression", wintypes.DWORD), ("biSizeImage", wintypes.DWORD),
                ("biXPelsPerMeter", wintypes.LONG), ("biYPelsPerMeter", wintypes.LONG),
                ("biClrUsed", wintypes.DWORD), ("biClrImportant", wintypes.DWORD)]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wintypes.DWORD * 3)]


def _sig(lib, name, res, *args):
    f = getattr(lib, name)
    f.restype, f.argtypes = res, list(args)
    return f


_sig(user32, "EnumWindows", wintypes.BOOL, WNDENUMPROC, wintypes.LPARAM)
_sig(user32, "IsWindow", wintypes.BOOL, HWND)
_sig(user32, "IsWindowVisible", wintypes.BOOL, HWND)
_sig(user32, "IsIconic", wintypes.BOOL, HWND)
_sig(user32, "IsHungAppWindow", wintypes.BOOL, HWND)
_sig(user32, "GetWindowTextLengthW", ctypes.c_int, HWND)
_sig(user32, "GetWindowTextW", ctypes.c_int, HWND, wintypes.LPWSTR, ctypes.c_int)
_sig(user32, "GetWindowLongPtrW", ctypes.c_ssize_t, HWND, ctypes.c_int)
_sig(user32, "GetWindow", HWND, HWND, wintypes.UINT)
_sig(user32, "GetWindowThreadProcessId", wintypes.DWORD, HWND, ctypes.POINTER(wintypes.DWORD))
_sig(user32, "GetWindowRect", wintypes.BOOL, HWND, ctypes.POINTER(wintypes.RECT))
_sig(user32, "PrintWindow", wintypes.BOOL, HWND, HDC, wintypes.UINT)
_sig(user32, "GetDC", HDC, HWND)
_sig(user32, "ReleaseDC", ctypes.c_int, HWND, HDC)
try:
    _sig(user32, "SetThreadDpiAwarenessContext", ctypes.c_void_p, ctypes.c_void_p)
except AttributeError:                              # Windows 10 before 1607
    pass
_sig(gdi32, "CreateCompatibleDC", HDC, HDC)
_sig(gdi32, "CreateCompatibleBitmap", HBITMAP, HDC, ctypes.c_int, ctypes.c_int)
_sig(gdi32, "CreateDIBSection", HBITMAP, HDC, ctypes.POINTER(BITMAPINFO), wintypes.UINT,
     ctypes.POINTER(ctypes.c_void_p), wintypes.HANDLE, wintypes.DWORD)
_sig(gdi32, "SelectObject", HGDIOBJ, HDC, HGDIOBJ)
_sig(gdi32, "DeleteObject", wintypes.BOOL, HGDIOBJ)
_sig(gdi32, "DeleteDC", wintypes.BOOL, HDC)
_sig(gdi32, "StretchBlt", wintypes.BOOL, HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
     HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.DWORD)
_sig(gdi32, "PatBlt", wintypes.BOOL, HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
     wintypes.DWORD)
_sig(gdi32, "SetStretchBltMode", ctypes.c_int, HDC, ctypes.c_int)
_sig(gdi32, "SetBrushOrgEx", wintypes.BOOL, HDC, ctypes.c_int, ctypes.c_int, ctypes.c_void_p)
_sig(gdi32, "GdiFlush", wintypes.BOOL)
_sig(kernel32, "OpenProcess", wintypes.HANDLE, wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
_sig(kernel32, "CloseHandle", wintypes.BOOL, wintypes.HANDLE)
_sig(kernel32, "QueryFullProcessImageNameW", wintypes.BOOL, wintypes.HANDLE, wintypes.DWORD,
     wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD))
if dwmapi:
    _sig(dwmapi, "DwmGetWindowAttribute", ctypes.c_long, HWND, wintypes.DWORD, ctypes.c_void_p,
         wintypes.DWORD)


class _PerMonitorDpi:
    """with _PerMonitorDpi(): ... - real pixel sizes for this thread, restored afterwards."""

    def __enter__(self):
        f = getattr(user32, "SetThreadDpiAwarenessContext", None)
        self.old = f(DPI_PER_MONITOR_V2) if f else None
        return self

    def __exit__(self, *_):
        if self.old:
            user32.SetThreadDpiAwarenessContext(ctypes.c_void_p(self.old))


# --------------------------------------------------------------------------- listing
def _title(hwnd) -> str:
    n = user32.GetWindowTextLengthW(hwnd)
    if n <= 0:
        return ""
    buf = ctypes.create_unicode_buffer(n + 1)
    user32.GetWindowTextW(hwnd, buf, n + 1)
    return buf.value.strip()


def _pid(hwnd) -> int:
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return pid.value


def _exe(pid: int) -> str:
    h = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not h:
        return ""
    try:
        buf = ctypes.create_unicode_buffer(1024)
        size = wintypes.DWORD(1024)
        if kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size)):
            return os.path.basename(buf.value)
        return ""
    finally:
        kernel32.CloseHandle(h)


def _cloaked(hwnd) -> bool:
    if not dwmapi:
        return False
    v = wintypes.DWORD()
    dwmapi.DwmGetWindowAttribute(hwnd, DWMWA_CLOAKED, ctypes.byref(v), ctypes.sizeof(v))
    return bool(v.value)


def _rect(hwnd) -> tuple[int, int, int, int]:
    r = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    return r.left, r.top, r.right, r.bottom


def _frame(hwnd) -> tuple[int, int, int, int]:
    """Visible window bounds (without the invisible resize border / shadow)."""
    if dwmapi:
        r = wintypes.RECT()
        if dwmapi.DwmGetWindowAttribute(hwnd, DWMWA_EXTENDED_FRAME_BOUNDS, ctypes.byref(r),
                                        ctypes.sizeof(r)) == 0 and r.right > r.left:
            return r.left, r.top, r.right, r.bottom
    return _rect(hwnd)


SKIP_CLASSES_TITLES = {"Program Manager", "Windows Input Experience", "Settings", ""}


def list_windows(exclude_pid: int | None = None, limit: int = 40) -> list[dict]:
    """Top-level app windows, front-most first:
    [{hwnd, title, exe, size:(w, h), minimized}]"""
    exclude_pid = os.getpid() if exclude_pid is None else exclude_pid
    out: list[dict] = []
    with _PerMonitorDpi():
        def cb(hwnd, _lp):
            try:
                if not user32.IsWindowVisible(hwnd) or _cloaked(hwnd):
                    return True
                if user32.GetWindow(hwnd, GW_OWNER):
                    return True
                ex = user32.GetWindowLongPtrW(hwnd, GWL_EXSTYLE)
                if ex & (WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE):
                    return True
                title = _title(hwnd)
                if title in SKIP_CLASSES_TITLES:
                    return True
                pid = _pid(hwnd)
                if pid == exclude_pid:
                    return True
                minimized = bool(user32.IsIconic(hwnd))
                l, t, r, b = _frame(hwnd)
                if not minimized and (r - l < 120 or b - t < 80):
                    return True
                out.append({"hwnd": int(hwnd), "title": title, "exe": _exe(pid),
                            "size": (r - l, b - t), "minimized": minimized})
            except OSError:
                pass
            return len(out) < limit
        user32.EnumWindows(WNDENUMPROC(cb), 0)
    return out


def is_alive(hwnd: int) -> bool:
    return bool(hwnd) and bool(user32.IsWindow(hwnd))


def find_window(saved: dict, windows: list[dict] | None = None) -> dict | None:
    """Find a remembered window again: same handle, else same app + title, else same app."""
    windows = list_windows() if windows is None else windows
    hwnd, exe, title = saved.get("hwnd"), (saved.get("exe") or "").lower(), saved.get("title") or ""
    for w in windows:
        if w["hwnd"] == hwnd and w["exe"].lower() == exe:
            return w
    same_app = [w for w in windows if exe and w["exe"].lower() == exe]
    for w in same_app:
        if w["title"] == title:
            return w
    return same_app[0] if same_app else None


# --------------------------------------------------------------------------- grabbing
class WindowGrabber:
    """grab() -> BGRA bytes of exactly out_w x out_h (window fitted, black bars),
    or None when the window is minimized / closed / not responding."""

    def __init__(self, hwnd: int, out_w: int, out_h: int):
        self.hwnd = hwnd
        self.out_w, self.out_h = out_w, out_h
        self.screen_dc = user32.GetDC(None)
        self.src_dc = gdi32.CreateCompatibleDC(self.screen_dc)
        self.dst_dc = gdi32.CreateCompatibleDC(self.screen_dc)
        self.src_bmp, self.src_size, self.src_old = None, (0, 0), None
        bi = BITMAPINFO()
        h = bi.bmiHeader
        h.biSize, h.biWidth, h.biHeight = ctypes.sizeof(BITMAPINFOHEADER), out_w, -out_h   # top-down
        h.biPlanes, h.biBitCount, h.biCompression = 1, 32, 0
        self.bits = ctypes.c_void_p()
        self.dst_bmp = gdi32.CreateDIBSection(self.dst_dc, ctypes.byref(bi), 0, ctypes.byref(self.bits),
                                              None, 0)
        if not self.dst_bmp:
            self.close()
            raise OSError("CreateDIBSection failed")
        self.dst_old = gdi32.SelectObject(self.dst_dc, self.dst_bmp)
        gdi32.SetStretchBltMode(self.dst_dc, HALFTONE)
        gdi32.SetBrushOrgEx(self.dst_dc, 0, 0, None)

    def _ensure_src(self, w, h):
        if self.src_size == (w, h):
            return
        if self.src_bmp:
            gdi32.SelectObject(self.src_dc, self.src_old)
            gdi32.DeleteObject(self.src_bmp)
        self.src_bmp = gdi32.CreateCompatibleBitmap(self.screen_dc, w, h)
        self.src_old = gdi32.SelectObject(self.src_dc, self.src_bmp)
        self.src_size = (w, h)

    def grab(self) -> bytes | None:
        hwnd = self.hwnd
        if not user32.IsWindow(hwnd) or user32.IsIconic(hwnd) or user32.IsHungAppWindow(hwnd):
            return None
        with _PerMonitorDpi():
            wl, wt, wr, wb = _rect(hwnd)
            fl, ft, fr, fb = _frame(hwnd)
            w, h = wr - wl, wb - wt
            if w < 8 or h < 8:
                return None
            self._ensure_src(w, h)
            if not user32.PrintWindow(hwnd, self.src_dc, PW_RENDERFULLCONTENT):
                return None
            # crop to the visible frame, fit into the output keeping the aspect ratio
            cx, cy = max(0, fl - wl), max(0, ft - wt)
            cw, ch = min(w - cx, fr - fl), min(h - cy, fb - ft)
            if cw < 8 or ch < 8:
                cx, cy, cw, ch = 0, 0, w, h
            s = min(self.out_w / cw, self.out_h / ch)
            fw, fh = max(1, round(cw * s)), max(1, round(ch * s))
            ox, oy = (self.out_w - fw) // 2, (self.out_h - fh) // 2
            gdi32.PatBlt(self.dst_dc, 0, 0, self.out_w, self.out_h, BLACKNESS)
            gdi32.StretchBlt(self.dst_dc, ox, oy, fw, fh, self.src_dc, cx, cy, cw, ch, SRCCOPY)
            gdi32.GdiFlush()
        return ctypes.string_at(self.bits, self.out_w * self.out_h * 4)

    def close(self):
        if getattr(self, "src_bmp", None):
            gdi32.SelectObject(self.src_dc, self.src_old)
            gdi32.DeleteObject(self.src_bmp)
            self.src_bmp = None
        if getattr(self, "dst_bmp", None):
            gdi32.SelectObject(self.dst_dc, self.dst_old)
            gdi32.DeleteObject(self.dst_bmp)
            self.dst_bmp = None
        for dc in ("src_dc", "dst_dc"):
            if getattr(self, dc, None):
                gdi32.DeleteDC(getattr(self, dc))
                setattr(self, dc, None)
        if getattr(self, "screen_dc", None):
            user32.ReleaseDC(None, self.screen_dc)
            self.screen_dc = None

    def __del__(self):
        try:
            self.close()
        except Exception:
            pass


def output_size(hwnd: int, max_w: int = 1920, max_h: int = 1080) -> tuple[int, int]:
    """Video size for a window: its current size, scaled down to fit, even numbers."""
    with _PerMonitorDpi():
        l, t, r, b = _frame(hwnd)
    w, h = max(160, r - l), max(120, b - t)
    s = min(1.0, max_w / w, max_h / h)
    return max(2, int(w * s) // 2 * 2), max(2, int(h * s) // 2 * 2)


# --------------------------------------------------------------------------- previews
def _png(w: int, h: int, bgra: bytes) -> bytes:
    rgb = bytearray(w * h * 3)
    rgb[0::3], rgb[1::3], rgb[2::3] = bgra[2::4], bgra[1::4], bgra[0::4]
    stride = w * 3
    raw = b"".join(b"\x00" + bytes(rgb[y * stride:(y + 1) * stride]) for y in range(h))

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def thumbnail(hwnd: int, max_w: int = 320, max_h: int = 200) -> str | None:
    """Base64 PNG preview of a window (for tk.PhotoImage(data=...)), or None."""
    try:
        w, h = output_size(hwnd, max_w, max_h)
        g = WindowGrabber(hwnd, w, h)
    except OSError:
        return None
    try:
        frame = g.grab()
    finally:
        g.close()
    return base64.b64encode(_png(w, h, frame)).decode("ascii") if frame else None
