#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["yt-dlp[default]"]
# ///
"""
ytdl-mac-basic — Téléchargeur de vidéos YouTube navigable au clavier (usage personnel).

Utilisation interactive :   ./ytdl-mac-basic.py            (ou ./ytdl-mac-basic.py <url>)
Utilisation en ligne :      ./ytdl-mac-basic.py <url> --direct [--format audio-mp3] [-o ~/Movies]

Touches :
  ↑ / ↓ / Tab   changer de champ
  ← / →         déplacer le curseur (texte) ou changer le format
  (taper)       saisir / coller (Cmd+V) l'URL ou le dossier
  Ctrl-U        effacer le champ
  Entrée        lancer le téléchargement
  Ctrl-O        ouvrir le dossier de destination dans le Finder
  Échap         annuler le téléchargement en cours / quitter
  Ctrl-C        quitter

Dépendances (voir README.md, vérifiables avec ./ytdl-mac-basic.py --check) :
  Python   yt-dlp[default]   installé automatiquement par uv (bloc « script » ci-dessus)
  Système  uv                exécute le script et gère les paquets Python
           ffmpeg + ffprobe  fusion audio/vidéo et conversion MP3/M4A
           deno ou node      moteur JavaScript exigé par YouTube
Les dépendances système ne sont jamais installées par le script : il vérifie au
démarrage qu'elles fonctionnent et indique sinon comment les installer.
"""

import argparse
import curses
import locale
import os
import shutil
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field

try:
    import yt_dlp
except ImportError:
    sys.exit("yt-dlp introuvable : lance le script via uv (./ytdl-mac-basic.py ou "
             "uv run --script ytdl-mac-basic.py), pas avec python3 directement.")

# --------------------------------------------------------------------------- #
#  Formats proposés
# --------------------------------------------------------------------------- #

FORMATS = [
    # (clé, libellé, options yt-dlp)
    ("best", "Vidéo — meilleure qualité (MP4)", {
        "format": "bv*+ba/b",
        "format_sort": ["res", "fps", "vcodec:h264", "ext:mp4:m4a"],
        "merge_output_format": "mp4",
    }),
    ("1080", "Vidéo — 1080p max (MP4)", {
        "format": "bv*[height<=1080]+ba/b[height<=1080]/b",
        "format_sort": ["res", "fps", "vcodec:h264", "ext:mp4:m4a"],
        "merge_output_format": "mp4",
    }),
    ("720", "Vidéo — 720p max (MP4)", {
        "format": "bv*[height<=720]+ba/b[height<=720]/b",
        "format_sort": ["res", "fps", "vcodec:h264", "ext:mp4:m4a"],
        "merge_output_format": "mp4",
    }),
    ("480", "Vidéo — 480p max (MP4, léger)", {
        "format": "bv*[height<=480]+ba/b[height<=480]/b",
        "format_sort": ["res", "fps", "vcodec:h264", "ext:mp4:m4a"],
        "merge_output_format": "mp4",
    }),
    ("audio-mp3", "Audio seul — MP3 192 kb/s", {
        "format": "ba/b",
        "postprocessors": [{"key": "FFmpegExtractAudio",
                            "preferredcodec": "mp3", "preferredquality": "192"}],
    }),
    ("audio-m4a", "Audio seul — M4A (sans réencodage)", {
        "format": "ba[ext=m4a]/ba/b",
        "postprocessors": [{"key": "FFmpegExtractAudio", "preferredcodec": "m4a"}],
    }),
]
FORMAT_KEYS = [f[0] for f in FORMATS]

APP_NAME = "ytdl-mac-basic"
DEFAULT_DIR = "~/Downloads"

FIELD_URL, FIELD_FORMAT, FIELD_DIR, FIELD_BUTTON = range(4)
FIELD_COUNT = 4


# --------------------------------------------------------------------------- #
#  Utilitaires
# --------------------------------------------------------------------------- #

def read_clipboard() -> str:
    if shutil.which("pbpaste"):
        try:
            return subprocess.run(["pbpaste"], capture_output=True, text=True,
                                  timeout=2).stdout.strip()
        except Exception:
            pass
    return ""


def looks_like_youtube(text: str) -> bool:
    t = text.lower()
    return t.startswith(("http://", "https://")) and (
        "youtube.com/" in t or "youtu.be/" in t)


def human_bytes(n) -> str:
    if not n:
        return "?"
    n = float(n)
    for unit in ("o", "Ko", "Mo", "Go"):
        if n < 1024:
            return f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} To"


def human_time(s) -> str:
    if s is None:
        return "--:--"
    s = int(s)
    h, rem = divmod(s, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def js_runtimes() -> dict:
    """YouTube exige désormais un moteur JavaScript : on active ceux présents."""
    rt = {}
    for name in ("deno", "node", "bun"):
        if shutil.which(name):
            rt[name] = {}
    return rt or {"deno": {}}


# --------------------------------------------------------------------------- #
#  Dépendances système (non installées par le script)
# --------------------------------------------------------------------------- #

IS_MAC = sys.platform == "darwin"

# (binaires acceptés, rôle, commande d'installation macOS, autres systèmes)
SYSTEM_DEPS = [
    (("ffmpeg",), "fusion audio/vidéo, conversion MP3/M4A",
     "brew install ffmpeg", "sudo apt install ffmpeg"),
    (("ffprobe",), "analyse des fichiers (fourni avec ffmpeg)",
     "brew install ffmpeg", "sudo apt install ffmpeg"),
    (("deno", "node", "bun"), "moteur JavaScript exigé par YouTube",
     "brew install deno", "curl -fsSL https://deno.land/install.sh | sh"),
]


def _runs(exe: str) -> bool:
    """Vrai si le binaire s'exécute réellement (et pas seulement présent dans le PATH)."""
    for flag in ("-version", "--version"):
        try:
            if subprocess.run([exe, flag], capture_output=True, timeout=15).returncode == 0:
                return True
        except Exception:
            return False
    return False


def check_system_deps() -> list:
    """Renvoie [(nom affiché, binaire trouvé ou None, rôle, commande d'installation)]."""
    report = []
    for exes, role, mac_cmd, other_cmd in SYSTEM_DEPS:
        found = next((e for e in exes if shutil.which(e) and _runs(e)), None)
        broken = next((e for e in exes if shutil.which(e) and not _runs(e)), None)
        hint = mac_cmd if IS_MAC else other_cmd
        if found is None and broken:
            hint = (f"{broken} est présent mais ne se lance pas : "
                    + (f"brew reinstall {broken}" if IS_MAC else "réinstalle-le"))
        report.append((" / ".join(exes), found, role, hint))
    return report


def print_deps_report(report) -> bool:
    print("Dépendances système de ytdl-mac-basic :\n")
    for name, found, role, hint in report:
        if found:
            print(f"  ✓ {name:<18} {role}  ({shutil.which(found)})")
        else:
            print(f"  ✗ {name:<18} {role}\n      → {hint}")
    ok = all(found for _, found, _, _ in report)
    print("\nTout est prêt." if ok else "\nInstalle les éléments manquants puis relance.")
    return ok


class Cancelled(Exception):
    pass


# --------------------------------------------------------------------------- #
#  Téléchargement (thread de fond, aucun appel curses ici)
# --------------------------------------------------------------------------- #

@dataclass
class Job:
    url: str
    fmt_index: int
    out_dir: str
    status: str = "Préparation…"
    title: str = ""
    percent: float = 0.0
    speed: float | None = None
    eta: float | None = None
    downloaded: int = 0
    total: int = 0
    part: int = 0
    done: bool = False
    ok: bool = False
    error: str = ""
    filepath: str = ""
    cancel: threading.Event = field(default_factory=threading.Event)


class QuietLogger:
    def __init__(self, job: Job):
        self.job = job

    def debug(self, msg):
        pass

    def info(self, msg):
        pass

    def warning(self, msg):
        pass

    def error(self, msg):
        self.job.error = msg.replace("ERROR: ", "").strip()


def build_opts(job: Job, quiet_logger=True) -> dict:
    opts = {
        "outtmpl": os.path.join(job.out_dir, "%(title)s [%(id)s].%(ext)s"),
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "windowsfilenames": False,
        "js_runtimes": js_runtimes(),
    }
    if quiet_logger:
        opts["logger"] = QuietLogger(job)
    opts.update(FORMATS[job.fmt_index][2])
    return opts


def run_job(job: Job):
    def progress_hook(d):
        if job.cancel.is_set():
            raise Cancelled()
        st = d.get("status")
        if st == "downloading":
            if d.get("downloaded_bytes", 0) < job.downloaded:
                job.part += 1  # nouveau flux (ex. audio après la vidéo)
            job.downloaded = d.get("downloaded_bytes") or 0
            job.total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            job.percent = (job.downloaded / job.total * 100) if job.total else 0.0
            job.speed = d.get("speed")
            job.eta = d.get("eta")
            job.status = "Téléchargement" + (f" (flux {job.part + 1})" if job.part else "")
        elif st == "finished":
            job.percent = 100.0
            job.status = "Flux téléchargé"

    def pp_hook(d):
        if d.get("status") == "started":
            pp = d.get("postprocessor", "")
            job.status = {"Merger": "Fusion audio + vidéo…",
                          "ExtractAudio": "Conversion audio…"}.get(pp, f"Traitement ({pp})…")
        elif d.get("status") == "finished":
            path = (d.get("info_dict") or {}).get("filepath")
            if path:
                job.filepath = path

    try:
        os.makedirs(job.out_dir, exist_ok=True)
        opts = build_opts(job)
        opts["progress_hooks"] = [progress_hook]
        opts["postprocessor_hooks"] = [pp_hook]
        with yt_dlp.YoutubeDL(opts) as ydl:
            job.status = "Récupération des informations…"
            info = ydl.extract_info(job.url, download=False)
            if job.cancel.is_set():
                raise Cancelled()
            job.title = info.get("title") or ""
            job.status = "Téléchargement"
            info = ydl.process_ie_result(info, download=True)
            reqs = info.get("requested_downloads") or []
            if reqs and reqs[-1].get("filepath"):
                job.filepath = reqs[-1]["filepath"]
        job.ok = True
        job.status = "Terminé ✓"
    except Cancelled:
        job.status = "Annulé"
        job.error = ""
    except Exception as e:  # yt_dlp.utils.DownloadError & co
        if job.cancel.is_set() or "Cancelled" in type(e).__name__:
            job.status = "Annulé"
            job.error = ""
        else:
            job.status = "Échec ✗"
            if not job.error:
                job.error = str(e).replace("ERROR: ", "").strip()
    finally:
        job.done = True


# --------------------------------------------------------------------------- #
#  Champ texte éditable
# --------------------------------------------------------------------------- #

class TextField:
    def __init__(self, text="", replace_on_type=False):
        self.text = text
        self.pos = len(text)
        # texte prérempli : la première frappe/collage le remplace au lieu de s'y ajouter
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

    def clear(self):
        self.text, self.pos = "", 0
        self.replace_on_type = False

    def view(self, width):
        """Renvoie (texte visible, position du curseur dans la vue)."""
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
    history: list = field(default_factory=list)  # (ok, titre, chemin/erreur)

    def busy(self):
        return self.job is not None and not self.job.done


def put(win, y, x, text, attr=0):
    h, w = win.getmaxyx()
    if y < 0 or y >= h or x >= w - 1:
        return
    try:
        win.addnstr(y, x, text, max(0, w - 1 - x), attr)
    except curses.error:
        pass


def C(n):
    return curses.color_pair(n) if curses.has_colors() else 0


def draw(stdscr, st: State):
    stdscr.erase()
    h, w = stdscr.getmaxyx()
    cursor_yx = None

    put(stdscr, 0, 2, APP_NAME, curses.A_BOLD | C(5))
    put(stdscr, 0, 3 + len(APP_NAME), "— téléchargeur YouTube", curses.A_DIM)
    put(stdscr, 1, 2, "─" * max(0, min(w - 4, 70)), curses.A_DIM)

    label_w = 12
    field_x = 4 + label_w
    field_w = max(10, w - field_x - 3)

    def row(y, idx, label):
        sel = st.focus == idx
        put(stdscr, y, 2, "▸" if sel else " ", C(4) | curses.A_BOLD)
        put(stdscr, y, 4, label, curses.A_BOLD if sel else 0)

    # URL
    y = 3
    row(y, FIELD_URL, "URL")
    vis, cpos = st.url.view(field_w)
    if st.url.text:
        put(stdscr, y, field_x, vis, C(4) if st.focus == FIELD_URL else 0)
    else:
        put(stdscr, y, field_x, "colle ou tape l'URL de la vidéo…", curses.A_DIM)
        cpos = 0
    if st.focus == FIELD_URL:
        cursor_yx = (y, field_x + cpos)

    # Format
    y = 5
    row(y, FIELD_FORMAT, "Format")
    label = FORMATS[st.fmt_index][1]
    if st.focus == FIELD_FORMAT:
        put(stdscr, y, field_x, f"◂ {label} ▸", C(2) | curses.A_BOLD)
    else:
        put(stdscr, y, field_x, f"  {label}")

    # Dossier
    y = 7
    row(y, FIELD_DIR, "Dossier")
    vis, cpos = st.out_dir.view(field_w)
    put(stdscr, y, field_x, vis, C(4) if st.focus == FIELD_DIR else 0)
    if st.focus == FIELD_DIR:
        cursor_yx = (y, field_x + cpos)

    # Bouton
    y = 9
    row(y, FIELD_BUTTON, "")
    btn = "[ Annuler (Échap) ]" if st.busy() else "[ Télécharger ]"
    attr = C(6) | curses.A_BOLD if st.focus == FIELD_BUTTON else C(3) | curses.A_BOLD
    put(stdscr, y, field_x, btn, attr)

    # Progression
    y = 11
    job = st.job
    if job:
        put(stdscr, y, 2, "─" * max(0, min(w - 4, 70)), curses.A_DIM)
        y += 1
        if job.title:
            put(stdscr, y, 2, "Titre  : ", curses.A_DIM)
            put(stdscr, y, 11, job.title, curses.A_BOLD)
            y += 1
        color = C(3) if job.ok else C(1) if job.done and not job.ok else C(2)
        put(stdscr, y, 2, "Statut : ", curses.A_DIM)
        put(stdscr, y, 11, job.status, color | curses.A_BOLD)
        y += 1
        bar_w = max(10, min(50, w - 40))
        filled = int(bar_w * job.percent / 100)
        bar = "█" * filled + "░" * (bar_w - filled)
        put(stdscr, y, 2, bar, color)
        info = f" {job.percent:5.1f} %"
        if not job.done and job.total:
            info += f"  {human_bytes(job.downloaded)}/{human_bytes(job.total)}"
            if job.speed:
                info += f"  {human_bytes(job.speed)}/s"
            info += f"  ETA {human_time(job.eta)}"
        put(stdscr, y, 2 + bar_w, info)
        y += 1
        if job.error:
            put(stdscr, y, 2, job.error, C(1))
            y += 1
        elif job.ok and job.filepath:
            put(stdscr, y, 2, "→ " + job.filepath.replace(os.path.expanduser("~"), "~"), C(3))
            y += 1

    if st.message:
        y += 1
        put(stdscr, y, 2, st.message, C(2))
        y += 1

    # Historique de la session
    if st.history and y + 3 < h - 1:
        y += 1
        put(stdscr, y, 2, "Cette session :", curses.A_DIM)
        y += 1
        for ok, title, extra in reversed(st.history):
            if y >= h - 2:
                break
            put(stdscr, y, 4, ("✓ " if ok else "✗ ") + title, C(3) if ok else C(1))
            y += 1

    help_line = ("↑↓ champ   ←→ curseur/format   Entrée télécharger   "
                 "Ctrl-U effacer   Ctrl-O ouvrir dossier   Échap annuler/quitter")
    put(stdscr, h - 1, 0, " " * (w - 1), C(6))
    put(stdscr, h - 1, 1, help_line, C(6))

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
        st.message = "Un téléchargement est déjà en cours."
        return
    url = st.url.text.strip()
    if not url:
        st.message = "Saisis d'abord une URL."
        st.focus = FIELD_URL
        return
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
        st.url = TextField(url)
    out_dir = os.path.expanduser(st.out_dir.text.strip() or DEFAULT_DIR)
    st.message = ""
    st.job = Job(url=url, fmt_index=st.fmt_index, out_dir=out_dir)
    threading.Thread(target=run_job, args=(st.job,), daemon=True).start()


def tui(stdscr, st: State, autostart: bool):
    curses.raw()
    stdscr.keypad(True)
    stdscr.timeout(150)  # rafraîchissement de la progression
    if curses.has_colors():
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

    if autostart:
        start_download(st)

    recorded = None
    while True:
        job = st.job
        if job and job.done and recorded is not job:
            recorded = job
            if job.status != "Annulé":
                st.history.append((job.ok, job.title or job.url,
                                   job.filepath if job.ok else job.error))
                if job.ok:
                    st.url.clear()
                    st.focus = FIELD_URL
                    curses.beep()

        draw(stdscr, st)
        try:
            key = stdscr.get_wch()
        except curses.error:
            continue  # timeout

        text_field = {FIELD_URL: st.url, FIELD_DIR: st.out_dir}.get(st.focus)

        if key in ("\x03",):  # Ctrl-C
            if st.busy():
                st.job.cancel.set()
            return
        if key == "\x1b":  # Échap (ou séquence d'échappement non reconnue)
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
                st.job.cancel.set()
                st.job.status = "Annulation…"
            else:
                return
        elif key in (curses.KEY_UP, curses.KEY_BTAB):
            st.focus = (st.focus - 1) % FIELD_COUNT
        elif key in (curses.KEY_DOWN, "\t"):
            st.focus = (st.focus + 1) % FIELD_COUNT
        elif key in ("\n", "\r", curses.KEY_ENTER):
            if st.focus == FIELD_BUTTON and st.busy():
                st.job.cancel.set()
                st.job.status = "Annulation…"
            else:
                start_download(st)
        elif key == "\x0f":  # Ctrl-O
            d = os.path.expanduser(st.out_dir.text.strip() or DEFAULT_DIR)
            if os.path.isdir(d):
                subprocess.Popen(["open", d], stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL)
            else:
                st.message = f"Le dossier n'existe pas encore : {d}"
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
                text_field.pos = 0; text_field.replace_on_type = False
            elif key in (curses.KEY_END, "\x05"):  # Ctrl-E
                text_field.pos = len(text_field.text); text_field.replace_on_type = False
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
#  Mode direct (sans interface)
# --------------------------------------------------------------------------- #

def run_direct(url: str, fmt_index: int, out_dir: str) -> int:
    job = Job(url=url, fmt_index=fmt_index, out_dir=out_dir)
    t = threading.Thread(target=run_job, args=(job,), daemon=True)
    t.start()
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
        t.join(timeout=5)
    sys.stderr.write("\n")
    if job.ok:
        print(job.filepath or job.title)
        return 0
    print(f"{job.status} {job.error}".strip(), file=sys.stderr)
    return 1


# --------------------------------------------------------------------------- #
#  Point d'entrée
# --------------------------------------------------------------------------- #

def main():
    parser = argparse.ArgumentParser(
        description="Téléchargeur YouTube (interface clavier).")
    parser.add_argument("url", nargs="?", default="", help="URL de la vidéo")
    parser.add_argument("-f", "--format", choices=FORMAT_KEYS, default="best",
                        help="format (défaut : best)")
    parser.add_argument("-o", "--dossier", default=DEFAULT_DIR,
                        help=f"dossier de destination (défaut : {DEFAULT_DIR})")
    parser.add_argument("-d", "--direct", action="store_true",
                        help="télécharge immédiatement sans interface")
    parser.add_argument("--check", action="store_true",
                        help="vérifie les dépendances système puis quitte")
    args = parser.parse_args()
    fmt_index = FORMAT_KEYS.index(args.format)

    report = check_system_deps()
    if args.check:
        sys.exit(0 if print_deps_report(report) else 1)
    if not all(found for _, found, _, _ in report):
        print_deps_report(report)
        sys.exit(1)

    if args.direct or not sys.stdout.isatty():
        if not args.url:
            parser.error("une URL est requise en mode direct")
        sys.exit(run_direct(args.url, fmt_index, os.path.expanduser(args.dossier)))

    url = args.url
    if not url:
        clip = read_clipboard()
        if looks_like_youtube(clip):
            url = clip  # préremplissage depuis le presse-papiers

    locale.setlocale(locale.LC_ALL, "")
    os.environ.setdefault("ESCDELAY", "25")
    st = State(url=TextField(url, replace_on_type=bool(url and not args.url)), out_dir=TextField(args.dossier), fmt_index=fmt_index)
    if url and not args.url:
        st.message = "URL du presse-papiers — Entrée pour télécharger, ou colle une autre URL."
    try:
        curses.wrapper(tui, st, bool(args.url))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
