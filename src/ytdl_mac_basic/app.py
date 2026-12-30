"""
ytdl-mac-basic — a minimal, keyboard-driven YouTube downloader for the macOS terminal.

Interactive:   ytdl-mac-basic            (or ytdl-mac-basic <url>)
Direct:        ytdl-mac-basic <url> --direct [--format audio-mp3] [-o ~/Movies]

Keys:
  ↑ / ↓ / Tab   move between fields
  ← / →         move the text cursor, or change the format
  (type)        type / paste (Cmd+V) the URL or the folder
  Ctrl-U        clear the field
  Enter         start the download
  Ctrl-O        open the destination folder in Finder
  Esc           cancel the running download / quit
  Ctrl-C        quit

Dependencies (see README.md, check them with ytdl-mac-basic --check):
  Python   yt-dlp[default]   declared in pyproject.toml, installed by uv
  System   ffmpeg + ffprobe  merges audio/video, converts to MP3/M4A
           deno or node      JavaScript runtime required by YouTube
System dependencies are never installed by the tool: it checks at startup that
they actually run, and explains how to install them otherwise.
"""

import argparse
import copy
import curses
import locale
import os
import subprocess
import sys
import textwrap
import threading
import time
from dataclasses import dataclass, field

from . import __version__
from .deps import (all_ok, check_system_deps, js_runtimes, print_deps_report,
                   stale_ytdlp_hint, ytdlp_version)
from .errors import explain_error
from .i18n import detect_language, set_language, t
from .log import display_path, logger, setup_logging

try:
    import yt_dlp
except ImportError:
    set_language(detect_language())
    sys.exit(t("no_ytdlp"))

# --------------------------------------------------------------------------- #
#  Formats
# --------------------------------------------------------------------------- #

_MP4_SORT = ["res", "fps", "vcodec:h264", "ext:mp4:m4a"]

FORMATS = [
    # (key, yt-dlp options); the label comes from i18n ("fmt_<key>")
    ("best", {"format": "bv*+ba/b", "format_sort": _MP4_SORT,
              "merge_output_format": "mp4"}),
    ("1080", {"format": "bv*[height<=1080]+ba/b[height<=1080]/b", "format_sort": _MP4_SORT,
              "merge_output_format": "mp4"}),
    ("720", {"format": "bv*[height<=720]+ba/b[height<=720]/b", "format_sort": _MP4_SORT,
             "merge_output_format": "mp4"}),
    ("480", {"format": "bv*[height<=480]+ba/b[height<=480]/b", "format_sort": _MP4_SORT,
             "merge_output_format": "mp4"}),
    ("audio-mp3", {"format": "ba/b",
                   "postprocessors": [{"key": "FFmpegExtractAudio",
                                       "preferredcodec": "mp3", "preferredquality": "192"}]}),
    ("audio-m4a", {"format": "ba[ext=m4a]/ba/b",
                   "postprocessors": [{"key": "FFmpegExtractAudio", "preferredcodec": "m4a"}]}),
]
FORMAT_KEYS = [f[0] for f in FORMATS]


def format_label(index: int) -> str:
    return t("fmt_" + FORMATS[index][0])


# Typical values shown before a URL is entered: (height, bytes per second range).
# None as height means "best available"; audio profiles have no height.
KB, MB = 1024, 1024 * 1024
MP3_BYTES_PER_SEC = 192_000 // 8  # audio-mp3 is re-encoded at 192 kb/s
TYPICAL = {
    "best": (None, (400 * KB, 3 * MB)),
    "1080": (1080, (400 * KB, 400 * KB)),
    "720": (720, (250 * KB, 250 * KB)),
    "480": (480, (120 * KB, 120 * KB)),
    "audio-mp3": ("audio", (MP3_BYTES_PER_SEC, MP3_BYTES_PER_SEC)),
    "audio-m4a": ("audio", (16 * KB, 16 * KB)),
}


APP_NAME = "ytdl-mac-basic"
DEFAULT_DIR = "~/Downloads"

FIELD_URL, FIELD_FORMAT, FIELD_DIR, FIELD_BUTTON = range(4)
FIELD_COUNT = 4


# --------------------------------------------------------------------------- #
#  Helpers
# --------------------------------------------------------------------------- #

def read_clipboard() -> str:
    try:
        return subprocess.run(["pbpaste"], capture_output=True, text=True,
                              timeout=2).stdout.strip()
    except Exception:
        return ""


def looks_like_youtube(text: str) -> bool:
    lower = text.lower()
    return lower.startswith(("http://", "https://")) and (
        "youtube.com/" in lower or "youtu.be/" in lower)


def human_bytes(n) -> str:
    if not n:
        return "?"
    n = float(n)
    units = t("units")
    for unit in units[:-1]:
        if n < 1024:
            return f"{n:.0f} {unit}" if n >= 100 else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} {units[-1]}"


def human_time(s) -> str:
    if s is None:
        return "--:--"
    s = int(s)
    h, rem = divmod(s, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


# --------------------------------------------------------------------------- #
#  Download (background thread, never touches curses)
# --------------------------------------------------------------------------- #

class Cancelled(Exception):
    pass


@dataclass
class Job:
    url: str
    fmt_index: int
    out_dir: str
    status: str = ""
    title: str = ""
    percent: float = 0.0
    speed: float | None = None
    eta: float | None = None
    downloaded: int = 0
    total: int = 0
    part: int = 0
    done: bool = False
    ok: bool = False
    cancelled: bool = False
    error: str = ""
    warnings: list = field(default_factory=list)  # dependency-related yt-dlp warnings
    filepath: str = ""
    cancel: threading.Event = field(default_factory=threading.Event)

    def __post_init__(self):
        self.status = self.status or t("st_preparing")


# yt-dlp warnings worth showing on screen: they explain dependency problems.
DEP_WARNING_NEEDLES = ("javascript runtime", "js runtime", "n challenge", "nsig",
                       "signature", "ffmpeg", "ffprobe")


def _clean(msg: str) -> str:
    return msg.replace("ERROR: ", "").replace("WARNING: ", "").strip()


class QuietLogger:
    """Keeps yt-dlp off the screen (it would break curses): errors and warnings go
    to the log file, and those explaining a dependency problem to the job."""

    def __init__(self, job: Job):
        self.job = job

    def debug(self, msg):
        pass

    def info(self, msg):
        pass

    def warning(self, msg):
        logger.warning("yt-dlp: %s", _clean(msg))
        text = _clean(msg)
        if any(n in text.lower() for n in DEP_WARNING_NEEDLES) and text not in self.job.warnings:
            self.job.warnings.append(text)

    def error(self, msg):
        logger.error("yt-dlp: %s", _clean(msg))
        self.job.error = _clean(msg)


def build_opts(job: Job) -> dict:
    opts = {
        "outtmpl": os.path.join(job.out_dir, "%(title)s [%(id)s].%(ext)s"),
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "windowsfilenames": False,
        "js_runtimes": js_runtimes(),
        "logger": QuietLogger(job),
    }
    opts.update(FORMATS[job.fmt_index][1])
    return opts


def run_job(job: Job):
    def progress_hook(d):
        if job.cancel.is_set():
            raise Cancelled()
        status = d.get("status")
        if status == "downloading":
            if d.get("downloaded_bytes", 0) < job.downloaded:
                job.part += 1  # a new stream started (e.g. audio after video)
            job.downloaded = d.get("downloaded_bytes") or 0
            job.total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            job.percent = (job.downloaded / job.total * 100) if job.total else 0.0
            job.speed = d.get("speed")
            job.eta = d.get("eta")
            job.status = t("st_downloading") + (
                t("st_stream", n=job.part + 1) if job.part else "")
        elif status == "finished":
            job.percent = 100.0
            job.status = t("st_stream_done")

    def postprocessor_hook(d):
        if d.get("status") == "started":
            pp = d.get("postprocessor", "")
            job.status = {"Merger": t("st_merging"),
                          "ExtractAudio": t("st_converting")}.get(pp) or t("st_processing", pp=pp)
        elif d.get("status") == "finished":
            path = (d.get("info_dict") or {}).get("filepath")
            if path:
                job.filepath = path

    def mark_cancelled():
        job.cancelled = True
        job.status = t("st_cancelled")
        job.error = ""

    logger.info("download start: %s (format %s) -> %s",
                job.url, FORMATS[job.fmt_index][0], job.out_dir)
    try:
        os.makedirs(job.out_dir, exist_ok=True)
        opts = build_opts(job)
        opts["progress_hooks"] = [progress_hook]
        opts["postprocessor_hooks"] = [postprocessor_hook]
        with yt_dlp.YoutubeDL(opts) as ydl:
            job.status = t("st_fetching")
            info = ydl.extract_info(job.url, download=False)
            if job.cancel.is_set():
                raise Cancelled()
            job.title = info.get("title") or ""
            job.status = t("st_downloading")
            info = ydl.process_ie_result(info, download=True)
            downloads = info.get("requested_downloads") or []
            if downloads and downloads[-1].get("filepath"):
                job.filepath = downloads[-1]["filepath"]
        job.ok = True
        job.status = t("st_done")
        logger.info("download done: %s", job.filepath)
    except Cancelled:
        mark_cancelled()
        logger.info("download cancelled")
    except Exception as e:  # yt_dlp.utils.DownloadError and friends
        if job.cancel.is_set() or "Cancelled" in type(e).__name__:
            mark_cancelled()
            logger.info("download cancelled")
        else:
            job.status = t("st_failed")
            if not job.error:
                job.error = _clean(str(e))
            logger.exception("download failed: %s", job.error)
    finally:
        job.done = True


# --------------------------------------------------------------------------- #
#  Quality preview: what each profile would give for a given video
# --------------------------------------------------------------------------- #

@dataclass
class ProfileInfo:
    height: int | str | None  # pixels, "audio", or None when unknown
    fps: float | None
    bytes_per_sec: float | None
    total_bytes: float | None


@dataclass
class VideoMeta:
    title: str
    channel: str
    duration: float | None


class SilentLogger:
    """yt-dlp logger for the background analysis: log file only."""

    def debug(self, msg):
        pass

    info = debug

    def warning(self, msg):
        logger.warning("yt-dlp (analysis): %s", _clean(msg))

    def error(self, msg):
        logger.error("yt-dlp (analysis): %s", _clean(msg))


def _stream_size(f: dict, duration) -> float | None:
    size = f.get("filesize") or f.get("filesize_approx")
    if not size and f.get("tbr") and duration:
        size = f["tbr"] * 125 * duration  # tbr is in kbit/s
    return size


def probe_profiles(url: str) -> tuple:
    """Fetch the video's metadata once, then let yt-dlp pick a format for every
    profile locally. Returns (VideoMeta, {profile key: ProfileInfo}).
    Nothing is downloaded."""
    base = {"quiet": True, "no_warnings": True, "noplaylist": True,
            "js_runtimes": js_runtimes(), "logger": SilentLogger()}
    with yt_dlp.YoutubeDL(base) as ydl:
        info = ydl.extract_info(url, download=False, process=False)
    if info.get("_type", "video") != "video":
        raise ValueError("not a single video")  # e.g. a playlist-only URL
    duration = info.get("duration")
    meta = VideoMeta(title=info.get("title") or "",
                     channel=info.get("channel") or info.get("uploader") or "",
                     duration=duration)
    results = {}
    for key, opts in FORMATS:
        with yt_dlp.YoutubeDL({**base, **opts}) as ydl:
            chosen = ydl.process_ie_result(copy.deepcopy(info), download=False)
        streams = chosen.get("requested_formats") or [chosen]
        sizes = [_stream_size(f, duration) for f in streams]
        total = sum(sizes) if all(sizes) else None
        if key == "audio-mp3" and duration:
            total = MP3_BYTES_PER_SEC * duration
        height = "audio" if key.startswith("audio") else chosen.get("height")
        results[key] = ProfileInfo(
            height=height, fps=chosen.get("fps"),
            bytes_per_sec=(total / duration) if total and duration else None,
            total_bytes=total)
    return meta, results


def resolution_text(height, fps=None) -> str:
    if height == "audio":
        return t("res_audio")
    if height is None:
        return t("res_best")
    label = f"{height}p" + (f"{round(fps)}" if fps and fps > 30 else "")
    return label + (" (4K)" if height >= 2160 else "")


def quality_line(key: str, probe) -> tuple:
    """Return (text, is_exact) describing the profile under the format field."""
    if probe is not None and key in probe:
        p = probe[key]
        parts = [resolution_text(p.height, p.fps)]
        if p.bytes_per_sec:
            parts.append(t("info_rate", rate=human_bytes(p.bytes_per_sec)))
        if p.total_bytes:
            parts.append(t("info_total", size=human_bytes(p.total_bytes)))
        return " · ".join(parts) + "  " + t("info_exact"), True
    height, (low, high) = TYPICAL[key]
    rate = human_bytes(low) if low == high else f"{human_bytes(low)}–{human_bytes(high)}"
    return (f"{resolution_text(height)} · {t('info_rate', rate=rate)}  "
            + t("info_typical")), False


# --------------------------------------------------------------------------- #
#  Editable text field
# --------------------------------------------------------------------------- #

class TextField:
    def __init__(self, text="", replace_on_type=False):
        self.text = text
        self.pos = len(text)
        # Prefilled text: the first keystroke or paste replaces it instead of appending.
        self.replace_on_type = replace_on_type

    def insert(self, s: str):
        if self.replace_on_type:
            self.clear()
        s = s.replace("\n", "").replace("\r", "").replace("\t", "")
        self.text = self.text[:self.pos] + s + self.text[self.pos:]
        self.pos += len(s)

    def backspace(self):
        self.replace_on_type = False
        if self.pos > 0:
            self.text = self.text[:self.pos - 1] + self.text[self.pos:]
            self.pos -= 1

    def delete(self):
        self.text = self.text[:self.pos] + self.text[self.pos + 1:]

    def move(self, d):
        self.replace_on_type = False
        self.pos = max(0, min(len(self.text), self.pos + d))

    def home(self):
        self.replace_on_type = False
        self.pos = 0

    def end(self):
        self.replace_on_type = False
        self.pos = len(self.text)

    def clear(self):
        self.text, self.pos = "", 0
        self.replace_on_type = False

    def view(self, width):
        """Return (visible text, cursor position within it)."""
        if width <= 1:
            return "", 0
        start = max(0, self.pos - width + 1)
        return self.text[start:start + width], self.pos - start


# --------------------------------------------------------------------------- #
#  Interface
# --------------------------------------------------------------------------- #

@dataclass
class State:
    url: TextField
    out_dir: TextField
    fmt_index: int = 0
    focus: int = FIELD_URL
    job: Job | None = None
    message: str = ""
    history: list = field(default_factory=list)  # (ok, title)
    # Quality preview for the URL in the field (filled by a background thread)
    probe_url: str = ""          # URL the current/last probe was started for
    probe: dict | None = None    # {profile key: ProfileInfo} for probe_url
    probe_meta: VideoMeta | None = None
    probing: bool = False
    probe_failed: bool = False
    url_edited_at: float = 0.0

    def current_url(self) -> str:
        url = self.url.text.strip()
        if url and not url.startswith(("http://", "https://")):
            url = "https://" + url
        return url

    def busy(self):
        return self.job is not None and not self.job.done

    def cancel_job(self):
        self.job.cancel.set()
        self.job.status = t("st_cancelling")


def put_wrapped(win, y, x, text, attr=0, max_lines=4) -> int:
    """Write text over several lines instead of cutting it; return the next y."""
    h, w = win.getmaxyx()
    lines = textwrap.wrap(text, max(10, w - x - 2)) or [""]
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1][:-1] + "…"
    for line in lines:
        put(win, y, x, line, attr)
        y += 1
    return y


def put(win, y, x, text, attr=0):
    h, w = win.getmaxyx()
    if y < 0 or y >= h or x >= w - 1:
        return
    try:
        win.addnstr(y, x, text, max(0, w - 1 - x), attr)
    except curses.error:
        pass


def color(n):
    return curses.color_pair(n) if curses.has_colors() else 0


def draw(stdscr, st: State):
    stdscr.erase()
    h, w = stdscr.getmaxyx()
    cursor_yx = None

    put(stdscr, 0, 2, APP_NAME, curses.A_BOLD | color(5))
    put(stdscr, 0, 3 + len(APP_NAME), t("subtitle"), curses.A_DIM)
    put(stdscr, 1, 2, "─" * max(0, min(w - 4, 70)), curses.A_DIM)

    field_x = 16
    field_w = max(10, w - field_x - 3)

    def row(y, idx, label):
        selected = st.focus == idx
        put(stdscr, y, 2, "▸" if selected else " ", color(4) | curses.A_BOLD)
        put(stdscr, y, 4, label, curses.A_BOLD if selected else 0)

    # URL
    y = 3
    row(y, FIELD_URL, t("field_url"))
    visible, cpos = st.url.view(field_w)
    if st.url.text:
        put(stdscr, y, field_x, visible, color(4) if st.focus == FIELD_URL else 0)
    else:
        put(stdscr, y, field_x, t("url_placeholder"), curses.A_DIM)
        cpos = 0
    if st.focus == FIELD_URL:
        cursor_yx = (y, field_x + cpos)
    # Video title, channel and duration (from the background analysis)
    same_url = bool(st.url.text) and st.probe_url == st.current_url()
    if same_url and st.probing:
        put(stdscr, y + 1, field_x + 2, t("info_probing"), curses.A_DIM)
    elif same_url and st.probe_failed:
        put(stdscr, y + 1, field_x + 2, t("info_probe_failed"), color(1))
    elif same_url and st.probe_meta:
        meta = st.probe_meta
        details = " · ".join(x for x in (
            meta.channel, human_time(meta.duration) if meta.duration else "") if x)
        title = meta.title
        room = w - (field_x + 2) - (len(details) + 2 if details else 0) - 1
        if len(title) > room:  # shorten the title so channel and duration stay visible
            title = title[:max(1, room - 1)] + "…"
        put(stdscr, y + 1, field_x + 2, title, curses.A_BOLD)
        if details:
            put(stdscr, y + 1, field_x + 2 + len(title), "  " + details, curses.A_DIM)

    # Format
    y = 5
    row(y, FIELD_FORMAT, t("field_format"))
    label = format_label(st.fmt_index)
    if st.focus == FIELD_FORMAT:
        put(stdscr, y, field_x, f"◂ {label} ▸", color(2) | curses.A_BOLD)
    else:
        put(stdscr, y, field_x, f"  {label}")
    text, exact = quality_line(FORMATS[st.fmt_index][0], st.probe if same_url else None)
    put(stdscr, y + 1, field_x + 2, text, color(4) if exact else curses.A_DIM)

    # Folder
    y = 7
    row(y, FIELD_DIR, t("field_dir"))
    visible, cpos = st.out_dir.view(field_w)
    put(stdscr, y, field_x, visible, color(4) if st.focus == FIELD_DIR else 0)
    if st.focus == FIELD_DIR:
        cursor_yx = (y, field_x + cpos)

    # Button
    y = 9
    row(y, FIELD_BUTTON, "")
    button = t("btn_cancel") if st.busy() else t("btn_download")
    attr = color(6) if st.focus == FIELD_BUTTON else color(3)
    put(stdscr, y, field_x, button, attr | curses.A_BOLD)

    # Progress
    y = 11
    job = st.job
    if job:
        put(stdscr, y, 2, "─" * max(0, min(w - 4, 70)), curses.A_DIM)
        y += 1
        if job.title:
            put(stdscr, y, 2, t("label_title"), curses.A_DIM)
            put(stdscr, y, 11, job.title, curses.A_BOLD)
            y += 1
        tone = color(3) if job.ok else color(1) if job.done else color(2)
        put(stdscr, y, 2, t("label_status"), curses.A_DIM)
        put(stdscr, y, 11, job.status, tone | curses.A_BOLD)
        y += 1
        bar_w = max(10, min(50, w - 40))
        filled = int(bar_w * job.percent / 100)
        put(stdscr, y, 2, "█" * filled + "░" * (bar_w - filled), tone)
        info = f" {job.percent:5.1f} %"
        if not job.done and job.total:
            info += f"  {human_bytes(job.downloaded)}/{human_bytes(job.total)}"
            if job.speed:
                info += f"  {human_bytes(job.speed)}/s"
            info += f"  ETA {human_time(job.eta)}"
        put(stdscr, y, 2 + bar_w, info)
        y += 1
        for warning in job.warnings[:2]:
            y = put_wrapped(stdscr, y, 2, "⚠ " + warning, color(2), max_lines=2)
        if job.error:
            advice, update_helps = explain_error(job.error)
            if advice:
                y = put_wrapped(stdscr, y, 2, "→ " + advice, color(2) | curses.A_BOLD)
            y = put_wrapped(stdscr, y, 2, job.error, color(1))
            stale = stale_ytdlp_hint() if update_helps else None
            if stale:
                y = put_wrapped(stdscr, y, 2, "⚠ " + stale, color(2))
            put(stdscr, y, 2, t("log_details", path=display_path()), curses.A_DIM)
            y += 1
        elif job.ok and job.filepath:
            put(stdscr, y, 2, "→ " + job.filepath.replace(os.path.expanduser("~"), "~"),
                color(3))
            y += 1

    if st.message:
        y += 1
        put(stdscr, y, 2, st.message, color(2))
        y += 1

    # Session history
    if st.history and y + 3 < h - 1:
        y += 1
        put(stdscr, y, 2, t("history"), curses.A_DIM)
        y += 1
        for ok, title in reversed(st.history):
            if y >= h - 2:
                break
            put(stdscr, y, 4, ("✓ " if ok else "✗ ") + title, color(3) if ok else color(1))
            y += 1

    put(stdscr, h - 1, 0, " " * (w - 1), color(6))
    put(stdscr, h - 1, 1, t("help"), color(6))

    if cursor_yx and cursor_yx[0] < h and cursor_yx[1] < w - 1:
        try:
            curses.curs_set(1)
        except curses.error:
            pass
        stdscr.move(*cursor_yx)
    else:
        try:
            curses.curs_set(0)
        except curses.error:
            pass
    stdscr.refresh()


def start_download(st: State):
    if st.busy():
        st.message = t("msg_busy")
        return
    url = st.url.text.strip()
    if not url:
        st.message = t("msg_no_url")
        st.focus = FIELD_URL
        return
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
        st.url = TextField(url)
    out_dir = os.path.expanduser(st.out_dir.text.strip() or DEFAULT_DIR)
    st.message = ""
    st.job = Job(url=url, fmt_index=st.fmt_index, out_dir=out_dir)
    threading.Thread(target=run_job, args=(st.job,), daemon=True).start()


PROBE_DELAY = 0.6  # seconds without typing before analysing a new URL


def maybe_start_probe(st: State):
    url = st.current_url()
    if (st.probing or not looks_like_youtube(url) or url == st.probe_url
            or time.monotonic() - st.url_edited_at < PROBE_DELAY):
        return
    st.probe_url, st.probe, st.probe_meta = url, None, None
    st.probe_failed, st.probing = False, True

    def work():
        try:
            (meta, result), failed = probe_profiles(url), False
        except Exception:
            logger.exception("analysis failed: %s", url)
            meta, result, failed = None, None, True
        if st.probe_url == url:  # ignore results for a URL that was replaced
            st.probe_meta, st.probe, st.probe_failed = meta, result, failed
        st.probing = False

    threading.Thread(target=work, daemon=True).start()


def init_colors():
    if not curses.has_colors():
        return
    curses.start_color()
    try:
        curses.use_default_colors()
        bg = -1
    except curses.error:
        bg = curses.COLOR_BLACK
    curses.init_pair(1, curses.COLOR_RED, bg)
    curses.init_pair(2, curses.COLOR_YELLOW, bg)
    curses.init_pair(3, curses.COLOR_GREEN, bg)
    curses.init_pair(4, curses.COLOR_CYAN, bg)
    curses.init_pair(5, curses.COLOR_MAGENTA, bg)
    curses.init_pair(6, curses.COLOR_BLACK, curses.COLOR_CYAN)


def tui(stdscr, st: State, autostart: bool):
    curses.raw()
    stdscr.keypad(True)
    stdscr.timeout(150)  # refresh rate of the progress display
    init_colors()

    if autostart:
        start_download(st)

    recorded = None
    while True:
        job = st.job
        if job and job.done and recorded is not job:
            recorded = job
            if not job.cancelled:
                st.history.append((job.ok, job.title or job.url))
                if job.ok:
                    st.url.clear()
                    st.focus = FIELD_URL
                    curses.beep()

        maybe_start_probe(st)
        draw(stdscr, st)
        try:
            key = stdscr.get_wch()
        except curses.error:
            continue  # timeout

        text_field = {FIELD_URL: st.url, FIELD_DIR: st.out_dir}.get(st.focus)
        if text_field is st.url:
            st.url_edited_at = time.monotonic()

        if key == "\x03":  # Ctrl-C
            if st.busy():
                st.job.cancel.set()
            return
        if key == "\x1b":  # Esc, or an unrecognised escape sequence
            stdscr.nodelay(True)
            trailing = False
            try:
                while True:
                    stdscr.get_wch()
                    trailing = True
            except curses.error:
                pass
            stdscr.timeout(150)
            if trailing:
                continue
            if st.busy():
                st.cancel_job()
            else:
                return
        elif key in (curses.KEY_UP, curses.KEY_BTAB):
            st.focus = (st.focus - 1) % FIELD_COUNT
        elif key in (curses.KEY_DOWN, "\t"):
            st.focus = (st.focus + 1) % FIELD_COUNT
        elif key in ("\n", "\r", curses.KEY_ENTER):
            if st.focus == FIELD_BUTTON and st.busy():
                st.cancel_job()
            else:
                start_download(st)
        elif key == "\x0f":  # Ctrl-O
            folder = os.path.expanduser(st.out_dir.text.strip() or DEFAULT_DIR)
            if os.path.isdir(folder):
                subprocess.Popen(["open", folder], stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL)
            else:
                st.message = t("msg_no_dir", d=folder)
        elif key == curses.KEY_RESIZE:
            pass
        elif st.focus == FIELD_FORMAT:
            if key in (curses.KEY_LEFT, "h"):
                st.fmt_index = (st.fmt_index - 1) % len(FORMATS)
            elif key in (curses.KEY_RIGHT, "l", " "):
                st.fmt_index = (st.fmt_index + 1) % len(FORMATS)
            elif isinstance(key, str) and key.isdigit() and 1 <= int(key) <= len(FORMATS):
                st.fmt_index = int(key) - 1
        elif text_field is not None:
            if key == curses.KEY_LEFT:
                text_field.move(-1)
            elif key == curses.KEY_RIGHT:
                text_field.move(+1)
            elif key in (curses.KEY_HOME, "\x01"):  # Ctrl-A
                text_field.home()
            elif key in (curses.KEY_END, "\x05"):  # Ctrl-E
                text_field.end()
            elif key in (curses.KEY_BACKSPACE, "\x7f", "\x08"):
                text_field.backspace()
            elif key == curses.KEY_DC:
                text_field.delete()
            elif key == "\x15":  # Ctrl-U
                text_field.clear()
            elif isinstance(key, str) and key.isprintable():
                text_field.insert(key)
                st.message = ""


# --------------------------------------------------------------------------- #
#  Direct mode (no interface)
# --------------------------------------------------------------------------- #

def run_direct(url: str, fmt_index: int, out_dir: str) -> int:
    job = Job(url=url, fmt_index=fmt_index, out_dir=out_dir)
    thread = threading.Thread(target=run_job, args=(job,), daemon=True)
    thread.start()
    last = ""
    try:
        while not job.done:
            line = f"\r{job.status:<32} {job.percent:5.1f} %"
            if job.speed:
                line += f"  {human_bytes(job.speed)}/s  ETA {human_time(job.eta)}"
            if line != last:
                sys.stderr.write(line.ljust(80)[:100])
                sys.stderr.flush()
                last = line
            time.sleep(0.2)
    except KeyboardInterrupt:
        job.cancel.set()
        thread.join(timeout=5)
    sys.stderr.write("\n")
    if job.ok:
        print(job.filepath or job.title)
        return 0
    print(f"{job.status} {job.error}".strip(), file=sys.stderr)
    if job.cancelled:
        return 1
    advice, update_helps = explain_error(job.error)
    if advice:
        print("→ " + advice, file=sys.stderr)
    stale = stale_ytdlp_hint() if update_helps else None
    if stale:
        print("⚠ " + stale, file=sys.stderr)
    print(t("log_details", path=display_path()), file=sys.stderr)
    return 1


# --------------------------------------------------------------------------- #
#  Entry point
# --------------------------------------------------------------------------- #

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog=APP_NAME, description=t("cli_description"))
    parser.add_argument("url", nargs="?", default="", help=t("cli_url"))
    parser.add_argument("-f", "--format", choices=FORMAT_KEYS, default="best",
                        help=t("cli_format"))
    parser.add_argument("-o", "--output", default=DEFAULT_DIR, metavar="FOLDER",
                        help=t("cli_output", d=DEFAULT_DIR))
    parser.add_argument("-d", "--direct", action="store_true", help=t("cli_direct"))
    parser.add_argument("--check", action="store_true", help=t("cli_check"))
    parser.add_argument("--lang", choices=("en", "fr"), help=t("cli_lang"))
    return parser


def main():
    # The language must be known before building the (translated) help text.
    pre = argparse.ArgumentParser(add_help=False)
    pre.add_argument("--lang", choices=("en", "fr"))
    lang = pre.parse_known_args()[0].lang
    set_language(lang or detect_language())

    if sys.platform != "darwin":
        sys.exit(t("macos_only"))

    parser = build_parser()
    args = parser.parse_args()
    fmt_index = FORMAT_KEYS.index(args.format)

    setup_logging()
    report = check_system_deps()
    logger.info("start: ytdl-mac-basic %s, yt-dlp %s, %s", __version__, ytdlp_version(),
                "; ".join(f"{d.name}={'ok' if d.ok else 'missing'} {d.detail}".strip()
                          for d in report))
    if args.check:
        sys.exit(0 if print_deps_report(report) else 1)
    if not all_ok(report):
        print_deps_report(report)
        sys.exit(1)

    out_dir = os.path.expanduser(args.output)
    if args.direct or not sys.stdout.isatty():
        if not args.url:
            parser.error(t("cli_url_required"))
        sys.exit(run_direct(args.url, fmt_index, out_dir))

    url = args.url
    from_clipboard = False
    if not url:
        clip = read_clipboard()
        if looks_like_youtube(clip):
            url, from_clipboard = clip, True

    locale.setlocale(locale.LC_ALL, "")
    os.environ.setdefault("ESCDELAY", "25")
    st = State(url=TextField(url, replace_on_type=from_clipboard),
               out_dir=TextField(args.output), fmt_index=fmt_index)
    if from_clipboard:
        st.message = t("msg_clipboard")
    # Some yt-dlp warnings bypass the logger and write straight to stderr, which
    # would garble the curses screen: silence stderr while the interface runs.
    saved_stderr = os.dup(2)
    devnull = os.open(os.devnull, os.O_WRONLY)
    os.dup2(devnull, 2)
    try:
        curses.wrapper(tui, st, bool(args.url))
    except KeyboardInterrupt:
        pass
    finally:
        os.dup2(saved_stderr, 2)
        os.close(saved_stderr)
        os.close(devnull)


if __name__ == "__main__":
    main()
