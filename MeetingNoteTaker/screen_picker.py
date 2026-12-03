"""
"What should be recorded?" (V2.1, multi-source in V2.3)

  grab_screens()  - one preview frame per screen, taken with the same FFmpeg
                    grabber that records, so screen N in the picker is
                    exactly screen N in the video.
  grab_windows()  - the open app windows with a small preview each (V2.3).
  ScreenPicker    - tick up to 4 sources: whole screens, areas of a screen
                    and app windows, and choose ONE combined video or a
                    SEPARATE video per source. Counts down and uses the last
                    choice if nobody answers (auto-recorded calls never wait).
  AreaSelector    - drag a rectangle on a full-size screenshot of the
                    screen; saved as fractions so it works at any DPI.

A target is {"sources": [...], "output": "combined" | "separate"};
see screen_rec.py for the source format.
"""

import re
import subprocess
import tempfile
import threading
import tkinter as tk
from pathlib import Path
from tkinter import ttk

import screen_rec
import theme

PREVIEW_W = 1600
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
MAX = screen_rec.MAX_SOURCES


# --------------------------------------------------------------------------- text
def _screen_name(m: int) -> str:
    return f"Screen {m + 1}" + (" (main)" if m == 0 else "")


def _short(text: str, n: int) -> str:
    text = " ".join((text or "").split())
    return text if len(text) <= n else text[:n - 1].rstrip() + "…"


def app_name(exe: str) -> str:
    stem = Path(exe or "").stem
    known = {"ms-teams": "Teams", "teams": "Teams", "chrome": "Chrome", "msedge": "Edge",
             "firefox": "Firefox", "olk": "Outlook", "outlook": "Outlook", "winword": "Word",
             "excel": "Excel", "powerpnt": "PowerPoint", "zoom": "Zoom", "slack": "Slack",
             "code": "VS Code", "explorer": "File Explorer", "webex": "Webex", "notepad": "Notepad"}
    if stem.lower() in known:
        return known[stem.lower()]
    return (stem[:1].upper() + stem[1:]) if stem else "Window"


def describe_source(src: dict, screens: list | None = None) -> str:
    if src.get("kind") == "window":
        return f"{app_name(src.get('exe'))} window"
    m = int(src.get("monitor") or 0)
    area = src.get("area")
    if area:
        size = ""
        for s in screens or []:
            if s["index"] == m and s.get("native"):
                size = f" {round(s['native'][0] * area[2])}×{round(s['native'][1] * area[3])}"
        return f"{_screen_name(m)} · selected area{size}"
    return f"{_screen_name(m)} · whole screen"


def describe(target: dict | None, screens: list | None = None) -> str:
    srcs = screen_rec.sources_of(target)
    if not srcs:
        return "Audio only"
    if len(srcs) == 1:
        return describe_source(srcs[0], screens)
    how = "one combined video" if screen_rec.output_of(target) == "combined" else "separate videos"
    return " + ".join(describe_source(s, screens) for s in srcs) + f" ({how})"


# --------------------------------------------------------------------------- previews
def grab_screens(count: int | None = None) -> list[dict]:
    """[{index, png, native:(w,h)}] for every screen FFmpeg can capture."""
    ff = screen_rec.find_ffmpeg()
    if not ff:
        return []
    count = count or screen_rec.monitor_count()
    tmp = Path(tempfile.mkdtemp(prefix="nt_screens_"))
    results: dict[int, dict] = {}

    def one(i):
        png = tmp / f"screen_{i}.png"
        vf = (f"ddagrab=output_idx={i}:framerate=2,hwdownload,format=bgra,showinfo,"
              f"scale={PREVIEW_W}:-2")
        try:
            r = subprocess.run([ff, "-hide_banner", "-loglevel", "info", "-y", "-f", "lavfi", "-i", vf,
                                "-frames:v", "1", str(png)], capture_output=True, text=True,
                               timeout=20, creationflags=NO_WINDOW)
        except (OSError, subprocess.TimeoutExpired):
            return
        if png.exists():
            m = re.search(r"\bs:(\d+)x(\d+)", r.stderr or "")
            results[i] = {"index": i, "png": png,
                          "native": (int(m.group(1)), int(m.group(2))) if m else None}

    threads = [threading.Thread(target=one, args=(i,), daemon=True) for i in range(max(1, count))]
    for t in threads:
        t.start()
    for t in threads:
        t.join(25)
    return [results[i] for i in sorted(results)]


def grab_windows(limit: int = 24) -> list[dict]:
    """[{hwnd, title, exe, size, minimized, thumb (base64 PNG or None)}], front-most first."""
    try:
        import window_capture as wc
    except (ImportError, OSError):
        return []
    try:
        wins = wc.list_windows(limit=limit)
    except OSError:
        return []
    tw, th = theme.px(220), theme.px(130)
    for w in wins:
        w["thumb"] = None if w["minimized"] else wc.thumbnail(w["hwnd"], tw, th)
    return wins


def grab_all() -> tuple[list[dict], list[dict]]:
    """Screens and windows, grabbed in parallel."""
    out = {}
    t = threading.Thread(target=lambda: out.setdefault("w", grab_windows()), daemon=True)
    t.start()
    screens = grab_screens()
    t.join(30)
    return screens, out.get("w", [])


# --------------------------------------------------------------------------- area
class AreaSelector:
    """Drag a rectangle on a screenshot. on_done([x, y, w, h] fractions) or on_done(None)."""

    def __init__(self, parent, screen: dict, on_done):
        self.on_done, self.done = on_done, False
        self.w = w = tk.Toplevel(parent)
        w.title(f"Select the area to record - Screen {screen['index'] + 1}")
        w.attributes("-topmost", True)
        w.grab_set()
        w.protocol("WM_DELETE_WINDOW", self.cancel)
        full = tk.PhotoImage(master=w, file=str(screen["png"]))
        sw, sh = w.winfo_screenwidth(), w.winfo_screenheight()
        f = 1
        while full.width() / f > sw * 0.85 or full.height() / f > sh * 0.72:
            f += 1
        self.img = full.subsample(f) if f > 1 else full
        self.iw, self.ih = self.img.width(), self.img.height()
        self.native = screen.get("native")

        ttk.Label(w, text="Drag to select the part of the screen to record", style="H2.TLabel"
                  ).pack(anchor="w", padx=16, pady=(12, 0))
        ttk.Label(w, text="Only this area will appear in the video. Enter = use area, Esc = cancel.",
                  style="Muted.TLabel").pack(anchor="w", padx=16, pady=(2, 8))
        bar = ttk.Frame(w)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        self.lbl = ttk.Label(bar, text="No area selected yet", style="Muted.TLabel")
        self.lbl.pack(side="left")
        ttk.Button(bar, text="Cancel", command=self.cancel).pack(side="right")
        self.btn_ok = ttk.Button(bar, text="Use this area", style="Accent.TButton",
                                 command=self._use, state="disabled")
        self.btn_ok.pack(side="right", padx=6)

        self.c = c = tk.Canvas(w, width=self.iw, height=self.ih, highlightthickness=0, cursor="crosshair",
                               bg="#000000")
        c.pack(padx=16)
        c.create_image(0, 0, image=self.img, anchor="nw")
        self.shade = [c.create_rectangle(0, 0, 0, 0, fill="#000000", stipple="gray50", width=0)
                      for _ in range(4)]
        self.box = c.create_rectangle(0, 0, 0, 0, outline=theme.C["accent"], width=theme.px(2))
        self.rect = None
        c.bind("<ButtonPress-1>", self._press)
        c.bind("<B1-Motion>", self._drag)
        c.bind("<ButtonRelease-1>", self._release)
        w.bind("<Return>", lambda _e: self._use())
        w.bind("<Escape>", lambda _e: self.cancel())
        theme.scale_tree(w)
        w.update_idletasks()
        w.geometry(f"+{max(0, (sw - w.winfo_reqwidth()) // 2)}+{max(0, (sh - w.winfo_reqheight()) // 3)}")
        w.focus_force()

    def _press(self, e):
        self.x0, self.y0 = e.x, e.y

    def _drag(self, e):
        x0, y0 = self.x0, self.y0
        x1 = min(max(e.x, 0), self.iw)
        y1 = min(max(e.y, 0), self.ih)
        l, t, r, b = min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)
        self.rect = (l, t, r, b)
        c = self.c
        c.coords(self.box, l, t, r, b)
        c.coords(self.shade[0], 0, 0, self.iw, t)
        c.coords(self.shade[1], 0, b, self.iw, self.ih)
        c.coords(self.shade[2], 0, t, l, b)
        c.coords(self.shade[3], r, t, self.iw, b)
        if self.native:
            self.lbl.config(text=f"{round((r - l) / self.iw * self.native[0])} × "
                                 f"{round((b - t) / self.ih * self.native[1])} pixels")

    def _release(self, e):
        self._drag(e)
        ok = self.rect and (self.rect[2] - self.rect[0]) > 20 and (self.rect[3] - self.rect[1]) > 20
        self.btn_ok.state(["!disabled"] if ok else ["disabled"])

    def _use(self):
        if not self.rect or "disabled" in self.btn_ok.state():
            return
        l, t, r, b = self.rect
        self._finish([round(l / self.iw, 4), round(t / self.ih, 4),
                      round((r - l) / self.iw, 4), round((b - t) / self.ih, 4)])

    def _finish(self, area):
        if self.done:
            return
        self.done = True
        self.w.grab_release()
        self.w.destroy()
        self.on_done(("area", area))

    def cancel(self):
        if self.done:
            return
        self.done = True
        self.w.grab_release()
        self.w.destroy()
        self.on_done(("cancel", None))


# --------------------------------------------------------------------------- picker
def _key(src: dict):
    if src.get("kind") == "window":
        return ("window", int(src.get("hwnd") or 0))
    area = src.get("area")
    return ("screen", int(src.get("monitor") or 0), tuple(area) if area else None)


def resolve(target: dict | None, screens: list[dict], windows: list[dict]) -> dict | None:
    """The saved target with windows found again (handles change between sessions) and
    sources that no longer exist dropped. None if nothing is left."""
    import window_capture as wc
    have = {s["index"] for s in screens}
    out = []
    for src in screen_rec.sources_of(target):
        if src.get("kind") == "window":
            w = wc.find_window(src, windows) if windows else None
            if w:
                out.append({"kind": "window", "hwnd": w["hwnd"], "title": w["title"], "exe": w["exe"]})
        elif int(src.get("monitor") or 0) in have or not screens:
            out.append({"kind": "screen", "monitor": int(src.get("monitor") or 0), "area": src.get("area")})
    if not out:
        return None
    return {"sources": out, "output": screen_rec.output_of(target)}


class ScreenPicker:
    """on_done(target_or_None, remember: bool). None = audio only."""

    def __init__(self, parent, screens: list[dict], last: dict | None, on_done,
                 timeout_s: int | None = 20, exclude_capture: bool = False,
                 intro: str = "Audio is already recording. Tick the screens, areas or windows to record.",
                 windows: list[dict] | None = None, output: str = "combined",
                 action_text: str = "Start recording"):
        import settings as cfg
        self.on_done, self.done = on_done, False
        self.screens, self.windows = screens, windows or []
        first = {"kind": "screen", "monitor": screens[0]["index"], "area": None} if screens else None
        self.default = resolve(last, screens, self.windows) or \
            ({"sources": [first], "output": output} if first else None)
        self.sel: list[dict] = list(screen_rec.sources_of(self.default))
        self.timeout_s = timeout_s            # None = no countdown (choosing a default)
        self.remaining = timeout_s or 0
        self.counting = timeout_s is not None
        self.w = w = tk.Toplevel(parent)
        w.title("What should be recorded?")
        w.attributes("-topmost", True)
        w.protocol("WM_DELETE_WINDOW", lambda: self._finish(self.default))
        cfg.set_capture_excluded(w, exclude_capture)

        ttk.Label(w, text="What should be recorded?", style="H2.TLabel").pack(anchor="w", padx=18, pady=(16, 0))
        ttk.Label(w, text=intro + f"  Up to {MAX} at once.", style="Muted.TLabel"
                  ).pack(anchor="w", padx=18, pady=(2, 10))

        # bottom: remember / audio only / start
        bottom = ttk.Frame(w)
        bottom.pack(side="bottom", fill="x", padx=18, pady=(6, 16))
        self.remember = tk.BooleanVar(value=False)
        ttk.Checkbutton(bottom, text="Remember my choice and don't ask again",
                        variable=self.remember, command=self._touch).pack(side="left")
        self.btn_go = ttk.Button(bottom, text=action_text, style="Accent.TButton", command=self._go)
        self.btn_go.pack(side="right")
        ttk.Button(bottom, text="🎙  Audio only this time",
                   command=lambda: self._finish(None)).pack(side="right", padx=8)
        self.lbl_count = ttk.Label(w, text="", style="Warn.TLabel")
        self.lbl_count.pack(side="bottom", anchor="w", padx=18)

        # selection summary + output choice
        outer, panel = theme.card(w, padding=12)
        outer.pack(side="bottom", fill="x", padx=18, pady=(8, 4))
        top = ttk.Frame(panel, style="Card.TFrame")
        top.pack(fill="x")
        self.lbl_sel = ttk.Label(top, text="", style="Card.H3.TLabel")
        self.lbl_sel.pack(side="left")
        self.output = tk.StringVar(value=screen_rec.output_of(self.default) if self.default else output)
        self.rb = []
        for val, text in (("separate", "Separate video for each"),
                          ("combined", "One combined video (side by side)")):
            rb = ttk.Radiobutton(top, text=text, value=val, variable=self.output, style="Card.TRadiobutton",
                                 command=self._touch)
            rb.pack(side="right", padx=(12, 0))
            self.rb.append(rb)
        self.chips = ttk.Frame(panel, style="Card.TFrame")
        self.chips.pack(fill="x", pady=(8, 0))

        # tabs
        nb = ttk.Notebook(w)
        nb.pack(fill="both", expand=True, padx=18)
        self._imgs = []
        self.cards: dict = {}                  # key -> outer frame (border shows selection)
        self.screen_btns: dict = {}
        tab_s = ttk.Frame(nb, padding=8)
        nb.add(tab_s, text=f"  Screens ({len(screens)})  ")
        self._build_screens(tab_s)
        tab_w = ttk.Frame(nb, padding=8)
        nb.add(tab_w, text=f"  Windows ({len(self.windows)})  ")
        self._build_windows(tab_w)
        if any(s.get("kind") == "window" for s in self.sel):
            nb.select(tab_w)
        nb.bind("<<NotebookTabChanged>>", lambda _e: self._touch(), add="+")

        self._refresh()
        theme.scale_tree(w)
        if getattr(self, "_fit_windows", None):
            self._fit_windows()
        w.update_idletasks()
        sw, sh = w.winfo_screenwidth(), w.winfo_screenheight()
        w.geometry(f"+{max(0, (sw - w.winfo_reqwidth()) // 2)}+{max(0, (sh - w.winfo_reqheight()) // 5)}")
        w.lift()
        w.bell()
        self._tick()

    # ------------------------------------------------------------- building
    def _build_screens(self, parent):
        if not self.screens:
            ttk.Label(parent, text="No screen could be captured.", style="Muted.TLabel").pack(pady=20)
            return
        grid = ttk.Frame(parent)
        grid.pack()
        cols = min(3, len(self.screens))
        for n, s in enumerate(self.screens):
            full = tk.PhotoImage(master=self.w, file=str(s["png"]))
            f = max(1, round(full.width() / 360))
            thumb = full.subsample(f)
            self._imgs += [full, thumb]
            key = ("screen", s["index"], None)
            outer, card = theme.card(grid, padding=10)
            outer.configure(highlightthickness=theme.px(2))
            outer.grid(row=n // cols, column=n % cols, padx=6, pady=6, sticky="n")
            self.cards[key] = outer
            src = {"kind": "screen", "monitor": s["index"], "area": None}
            b = tk.Button(card, image=thumb, bd=0, cursor="hand2", relief="flat", highlightthickness=0,
                          command=lambda x=src: self._toggle(x))
            b.pack()
            b.bind("<Double-Button-1>", lambda _e, x=src: self._only(x))
            native = f"  ·  {s['native'][0]}×{s['native'][1]}" if s.get("native") else ""
            ttk.Label(card, text=_screen_name(s["index"]) + native, style="Card.H3.TLabel"
                      ).pack(anchor="w", pady=(8, 2))
            row = ttk.Frame(card, style="Card.TFrame")
            row.pack(fill="x")
            sb = ttk.Button(row, text="Whole screen", command=lambda x=src: self._toggle(x))
            sb.pack(side="left")
            self.screen_btns[key] = sb
            ttk.Button(row, text="＋ Add area…", command=lambda sc=s: self._select_area(sc)
                       ).pack(side="left", padx=6)

    def _build_windows(self, parent):
        if not self.windows:
            ttk.Label(parent, text="No app windows found.", style="Muted.TLabel").pack(pady=20)
            return
        ttk.Label(parent, text="A window is recorded even when other windows cover it. "
                               "Keep it open (not minimized) while recording.",
                  style="Muted.TLabel").pack(anchor="w", pady=(0, 6))
        holder = ttk.Frame(parent)
        holder.pack(fill="both", expand=True)
        canvas = tk.Canvas(holder, highlightthickness=0, bd=0, bg=theme.C["bg"])
        sb = ttk.Scrollbar(holder, orient="vertical", command=canvas.yview)
        inner = ttk.Frame(canvas)
        canvas.create_window(0, 0, window=inner, anchor="nw")
        canvas.configure(yscrollcommand=sb.set)
        cols = 4
        tw, th = theme.px(220), theme.px(130)
        for n, win in enumerate(self.windows):
            src = {"kind": "window", "hwnd": win["hwnd"], "title": win["title"], "exe": win["exe"]}
            key = _key(src)
            outer, card = theme.card(inner, padding=8)
            outer.configure(highlightthickness=theme.px(2))
            outer.grid(row=n // cols, column=n % cols, padx=5, pady=5, sticky="n")
            self.cards[key] = outer
            img = None
            if win.get("thumb"):
                try:
                    img = tk.PhotoImage(master=self.w, data=win["thumb"])
                    self._imgs.append(img)
                except tk.TclError:
                    img = None
            if not img:                         # same size as a preview, so all cards line up
                img = tk.PhotoImage(master=self.w, width=tw, height=th)
                img.put(theme.C["surface2"], to=(0, 0, tw, th))
                self._imgs.append(img)
            text = "" if win.get("thumb") else ("Minimized\n(restore it to see it)" if win["minimized"]
                                                else "No preview")
            b = tk.Button(card, image=img, text=text, compound="center", bd=0, cursor="hand2",
                          relief="flat", highlightthickness=0, width=tw, height=th, fg=theme.C["muted"],
                          bg=theme.C["surface"], command=lambda x=src: self._toggle(x))
            b.pack()
            b.bind("<Double-Button-1>", lambda _e, x=src: self._only(x))
            ttk.Label(card, text=app_name(win["exe"]), style="Card.H3.TLabel").pack(anchor="w", pady=(6, 0))
            ttk.Label(card, text=_short(win["title"], 30), style="Card.Muted.TLabel", width=30
                      ).pack(anchor="w")
        rows_visible = 2 if len(self.windows) > cols else 1
        n_rows = max(1, (len(self.windows) + cols - 1) // cols)
        canvas.pack(side="left", fill="both", expand=True)
        if len(self.windows) > cols * rows_visible:
            sb.pack(side="right", fill="y")

        def fit():                              # after DPI scaling of the paddings
            inner.update_idletasks()
            row_h = inner.winfo_reqheight() / n_rows
            canvas.configure(width=inner.winfo_reqwidth(), height=int(row_h * rows_visible) + theme.px(4),
                             scrollregion=(0, 0, inner.winfo_reqwidth(), inner.winfo_reqheight()))
        self._fit_windows = fit

        def wheel(e):
            canvas.yview_scroll(int(-e.delta / 120), "units")
        for wdg in (canvas, inner):
            wdg.bind("<Enter>", lambda _e: canvas.bind_all("<MouseWheel>", wheel))
            wdg.bind("<Leave>", lambda _e: canvas.unbind_all("<MouseWheel>"))

    # ------------------------------------------------------------- selection
    def _touch(self):
        """Any interaction: the user is there, so stop the countdown."""
        if self.counting:
            self.counting = False
            self.lbl_count.config(text="")

    def _toggle(self, src: dict):
        self._touch()
        key = _key(src)
        keys = [_key(s) for s in self.sel]
        if key in keys:
            self.sel.pop(keys.index(key))
        elif len(self.sel) >= MAX:
            self.lbl_count.config(text=f"You can record up to {MAX} at once. Remove one first.")
            return
        else:
            self.sel.append(src)
        self._refresh()

    def _only(self, src: dict):
        self._finish({"sources": [src], "output": self.output.get()})

    def _select_area(self, screen):
        self._touch()
        if len(self.sel) >= MAX:
            self.lbl_count.config(text=f"You can record up to {MAX} at once. Remove one first.")
            return

        def got(res):
            kind, area = res
            if kind == "area" and area and self.w.winfo_exists():
                src = {"kind": "screen", "monitor": screen["index"], "area": area}
                if _key(src) not in [_key(s) for s in self.sel]:
                    self.sel.append(src)
                self._refresh()
        AreaSelector(self.w, screen, got)

    def _refresh(self):
        keys = {_key(s) for s in self.sel}
        area_on = {k[1] for k in keys if k[0] == "screen" and k[2]}
        for key, outer in self.cards.items():
            on = key in keys or (key[0] == "screen" and key[1] in area_on)
            outer.configure(highlightbackground=theme.C["accent"] if on else theme.C["border"],
                            highlightcolor=theme.C["accent"] if on else theme.C["border"])
        for key, b in self.screen_btns.items():
            b.configure(text="✓ Whole screen" if key in keys else "Whole screen",
                        style="Accent.TButton" if key in keys else "TButton")
        n = len(self.sel)
        self.lbl_sel.config(text="Nothing selected - tick a screen, area or window" if not n
                            else f"Recording {n} of up to {MAX}:")
        for rb in self.rb:
            rb.state(["!disabled"] if n > 1 else ["disabled"])
        for c in self.chips.winfo_children():
            c.destroy()
        for s in self.sel:
            chip = tk.Frame(self.chips, bg=theme.C["accent_soft"], bd=0)
            chip.pack(side="left", padx=(0, 6))
            tk.Label(chip, text=describe_source(s, self.screens), bg=theme.C["accent_soft"],
                     fg=theme.C["text"], padx=theme.px(8), pady=theme.px(3)).pack(side="left")
            tk.Button(chip, text="✕", bd=0, relief="flat", cursor="hand2", bg=theme.C["accent_soft"],
                      fg=theme.C["muted"], activebackground=theme.C["accent_soft"], padx=theme.px(6),
                      command=lambda x=s: self._toggle(x)).pack(side="left")
        self.btn_go.state(["!disabled"] if n else ["disabled"])

    def _go(self):
        if self.sel:
            self._finish({"sources": list(self.sel), "output": self.output.get()})

    def _tick(self):
        if self.done or self.timeout_s is None:
            return
        if not self.counting:
            return
        if self.remaining <= 0:
            self._finish(self.default)
            return
        self.lbl_count.config(text=f"No choice in {self.remaining} s → recording "
                                   f"{describe(self.default, self.screens)}")
        self.remaining -= 1
        self.w.after(1000, self._tick)

    def _finish(self, target):
        if self.done:
            return
        self.done = True
        try:
            self.w.unbind_all("<MouseWheel>")
            self.w.destroy()
        except tk.TclError:
            pass
        self.on_done(target, bool(self.remember.get()))
