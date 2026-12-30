"""English / French interface strings.

French is used when the terminal locale (LC_ALL, LC_MESSAGES, LANG) or, failing
that, the macOS system language is French. English is used everywhere else.
"""

import os
import subprocess

SUPPORTED = ("en", "fr")

STRINGS = {
    # Header and fields
    "subtitle": {"en": "— YouTube downloader", "fr": "— téléchargeur YouTube"},
    "field_url": {"en": "URL", "fr": "URL"},
    "field_format": {"en": "Format", "fr": "Format"},
    "field_dir": {"en": "Folder", "fr": "Dossier"},
    "url_placeholder": {"en": "paste or type the video URL…",
                        "fr": "colle ou tape l'URL de la vidéo…"},
    "btn_download": {"en": "[ Download ]", "fr": "[ Télécharger ]"},
    "btn_cancel": {"en": "[ Cancel (Esc) ]", "fr": "[ Annuler (Échap) ]"},
    "label_title": {"en": "Title  : ", "fr": "Titre  : "},
    "label_status": {"en": "Status : ", "fr": "Statut : "},
    "history": {"en": "This session:", "fr": "Cette session :"},
    "help": {
        "en": "↑↓ field   ←→ cursor/format   Enter download   "
              "Ctrl-U clear   Ctrl-O open folder   Esc cancel/quit",
        "fr": "↑↓ champ   ←→ curseur/format   Entrée télécharger   "
              "Ctrl-U effacer   Ctrl-O ouvrir dossier   Échap annuler/quitter",
    },

    # Formats
    "fmt_best": {"en": "Video — best quality (MP4)", "fr": "Vidéo — meilleure qualité (MP4)"},
    "fmt_1080": {"en": "Video — up to 1080p (MP4)", "fr": "Vidéo — 1080p max (MP4)"},
    "fmt_720": {"en": "Video — up to 720p (MP4)", "fr": "Vidéo — 720p max (MP4)"},
    "fmt_480": {"en": "Video — up to 480p (MP4, small)", "fr": "Vidéo — 480p max (MP4, léger)"},
    "fmt_audio-mp3": {"en": "Audio only — MP3 192 kb/s", "fr": "Audio seul — MP3 192 kb/s"},
    "fmt_audio-m4a": {"en": "Audio only — M4A (no re-encoding)",
                      "fr": "Audio seul — M4A (sans réencodage)"},

    # Quality preview under the format field
    "res_audio": {"en": "audio only", "fr": "audio seul"},
    "res_best": {"en": "highest available", "fr": "la plus haute disponible"},
    "info_rate": {"en": "≈ {rate}/s", "fr": "≈ {rate}/s"},
    "info_total": {"en": "≈ {size} in total", "fr": "≈ {size} au total"},
    "info_exact": {"en": "(this video)", "fr": "(cette vidéo)"},
    "info_typical": {"en": "(typical)", "fr": "(typique)"},
    "info_probing": {"en": "Analysing the video…", "fr": "Analyse de la vidéo…"},
    "info_probe_failed": {"en": "Could not analyse this URL (you can still try to download it)",
                          "fr": "Analyse de l'URL impossible (tu peux quand même tenter le téléchargement)"},

    # Download status
    "st_preparing": {"en": "Preparing…", "fr": "Préparation…"},
    "st_fetching": {"en": "Fetching video info…", "fr": "Récupération des informations…"},
    "st_downloading": {"en": "Downloading", "fr": "Téléchargement"},
    "st_stream": {"en": " (stream {n})", "fr": " (flux {n})"},
    "st_stream_done": {"en": "Stream downloaded", "fr": "Flux téléchargé"},
    "st_merging": {"en": "Merging audio + video…", "fr": "Fusion audio + vidéo…"},
    "st_converting": {"en": "Converting audio…", "fr": "Conversion audio…"},
    "st_processing": {"en": "Processing ({pp})…", "fr": "Traitement ({pp})…"},
    "st_done": {"en": "Done ✓", "fr": "Terminé ✓"},
    "st_cancelling": {"en": "Cancelling…", "fr": "Annulation…"},
    "st_cancelled": {"en": "Cancelled", "fr": "Annulé"},
    "st_failed": {"en": "Failed ✗", "fr": "Échec ✗"},

    # Messages
    "msg_busy": {"en": "A download is already running.",
                 "fr": "Un téléchargement est déjà en cours."},
    "msg_no_url": {"en": "Enter a URL first.", "fr": "Saisis d'abord une URL."},
    "msg_no_dir": {"en": "This folder does not exist yet: {d}",
                   "fr": "Le dossier n'existe pas encore : {d}"},
    "msg_clipboard": {"en": "URL from the clipboard — press Enter to download, or paste another one.",
                      "fr": "URL du presse-papiers — Entrée pour télécharger, ou colle une autre URL."},

    # Advice for known errors
    "err_age": {"en": "This video is age-restricted: it requires signing in, which this tool does not support (use yt-dlp with your cookies).",
                "fr": "Vidéo soumise à une limite d'âge : il faut être connecté, ce que l'outil ne gère pas (utilise yt-dlp avec tes cookies)."},
    "err_unavailable": {"en": "This video cannot be downloaded: it is private, removed, members-only or blocked in your country.",
                        "fr": "Cette vidéo n'est pas téléchargeable : privée, supprimée, réservée aux membres ou bloquée dans ton pays."},
    "err_bad_url": {"en": "This URL is not recognised: paste the address of a YouTube video.",
                    "fr": "URL non reconnue : colle l'adresse d'une vidéo YouTube."},
    "err_disk_full": {"en": "The disk is full: free some space or choose another folder.",
                      "fr": "Le disque est plein : libère de la place ou choisis un autre dossier."},
    "err_ffmpeg": {"en": "ffmpeg failed: run ytdl-mac-basic --check, then brew reinstall ffmpeg if needed.",
                   "fr": "ffmpeg a échoué : lance ytdl-mac-basic --check, puis brew reinstall ffmpeg si besoin."},
    "err_formats": {"en": "YouTube did not provide the video formats: the JavaScript runtime or an outdated yt-dlp is the likely cause. Run ytdl-mac-basic --check, then {cmd}",
                    "fr": "YouTube n'a pas fourni les formats vidéo : le moteur JavaScript ou un yt-dlp trop ancien en est sans doute la cause. Lance ytdl-mac-basic --check, puis {cmd}"},
    "err_bot": {"en": "YouTube is asking to confirm you are not a bot, usually after many downloads from your connection. Wait a while, or update yt-dlp: {cmd}",
                "fr": "YouTube demande de confirmer que tu n'es pas un robot, en général après beaucoup de téléchargements depuis ta connexion. Patiente un moment, ou mets yt-dlp à jour : {cmd}"},
    "err_forbidden": {"en": "YouTube refused the download (HTTP 403), which a yt-dlp update usually fixes: {cmd}",
                      "fr": "YouTube a refusé le téléchargement (HTTP 403), ce qu'une mise à jour de yt-dlp corrige en général : {cmd}"},
    "err_network": {"en": "Network problem: check your Internet connection and try again.",
                    "fr": "Problème de réseau : vérifie ta connexion Internet et réessaie."},

    "log_details": {"en": "Details: {path}", "fr": "Détails : {path}"},

    # Units
    "units": {"en": ("B", "KB", "MB", "GB", "TB"), "fr": ("o", "Ko", "Mo", "Go", "To")},

    # System dependencies
    "dep_ffmpeg": {"en": "merges audio/video, converts to MP3/M4A",
                   "fr": "fusion audio/vidéo, conversion MP3/M4A"},
    "dep_ffprobe": {"en": "inspects media files (ships with ffmpeg)",
                    "fr": "analyse des fichiers (fourni avec ffmpeg)"},
    "dep_js": {"en": "JavaScript runtime required by YouTube",
               "fr": "moteur JavaScript exigé par YouTube"},
    "dep_broken": {"en": "{exe} is installed but does not run: brew reinstall {exe}",
                   "fr": "{exe} est présent mais ne se lance pas : brew reinstall {exe}"},
    "dep_too_old": {"en": "{exe} {version} is too old (yt-dlp needs {min} or later)",
                    "fr": "{exe} {version} est trop ancien (yt-dlp exige {min} ou plus récent)"},
    "dep_too_old_hint": {"en": "update {exe} to {min} or later, or install Deno: brew install deno",
                         "fr": "mets à jour {exe} en {min} ou plus, ou installe Deno : brew install deno"},
    "ytdlp_stale": {"en": "yt-dlp {version} is {days} days old and may no longer work with YouTube: {cmd}",
                    "fr": "yt-dlp {version} date de {days} jours et ne marche peut-être plus avec YouTube : {cmd}"},
    "dep_header": {"en": "System dependencies (install them yourself):\n",
                   "fr": "Dépendances système (à installer soi-même) :\n"},
    "dep_header_python": {"en": "Python dependencies (installed by uv):\n",
                          "fr": "Dépendances Python (installées par uv) :\n"},
    "dep_ytdlp": {"en": "downloads from YouTube", "fr": "téléchargement depuis YouTube"},
    "dep_ejs": {"en": "solves YouTube's JavaScript challenges",
                "fr": "résout les défis JavaScript de YouTube"},
    "dep_age": {"en": "released {days} days ago", "fr": "sortie il y a {days} jours"},
    "dep_ok": {"en": "\nAll set.", "fr": "\nTout est prêt."},
    "dep_missing": {"en": "\nInstall the missing items, then run again.",
                    "fr": "\nInstalle les éléments manquants puis relance."},

    # Command line
    "macos_only": {"en": "ytdl-mac-basic only runs on macOS. On other systems, use yt-dlp directly.",
                   "fr": "ytdl-mac-basic ne fonctionne que sur macOS. "
                         "Sur un autre système, utilise directement yt-dlp."},
    "no_ytdlp": {"en": "yt-dlp not found: install the tool with uv (uv tool install .) "
                       "or run it with uv run ytdl-mac-basic.",
                 "fr": "yt-dlp introuvable : installe l'outil avec uv (uv tool install .) "
                       "ou lance-le avec uv run ytdl-mac-basic."},
    "cli_description": {"en": "Minimal keyboard-driven YouTube downloader for macOS.",
                        "fr": "Téléchargeur YouTube minimaliste au clavier, pour macOS."},
    "cli_url": {"en": "video URL", "fr": "URL de la vidéo"},
    "cli_format": {"en": "format (default: best)", "fr": "format (défaut : best)"},
    "cli_output": {"en": "destination folder (default: {d})",
                   "fr": "dossier de destination (défaut : {d})"},
    "cli_direct": {"en": "download right away, without the interface",
                   "fr": "télécharge immédiatement sans interface"},
    "cli_check": {"en": "check system dependencies and exit",
                  "fr": "vérifie les dépendances système puis quitte"},
    "cli_lang": {"en": "interface language (default: detected from the system)",
                 "fr": "langue de l'interface (défaut : celle du système)"},
    "cli_url_required": {"en": "a URL is required in direct mode",
                         "fr": "une URL est requise en mode direct"},
}

_lang = "en"


def _from_locale_value(value: str):
    """'fr_FR.UTF-8' -> 'fr'; None for empty or neutral locales (C, POSIX)."""
    code = value.split(".")[0].split("@")[0]
    if not code or code in ("C", "POSIX"):
        return None
    return "fr" if code.lower().startswith("fr") else "en"


def detect_language() -> str:
    for var in ("LC_ALL", "LC_MESSAGES", "LANG"):
        lang = _from_locale_value(os.environ.get(var, ""))
        if lang:
            return lang
    try:
        out = subprocess.run(["defaults", "read", "-g", "AppleLanguages"],
                             capture_output=True, text=True, timeout=2).stdout
        first = next((line.strip(' \t",') for line in out.splitlines()
                      if line.strip(' \t",()')), "")
        if first.lower().startswith("fr"):
            return "fr"
    except Exception:
        pass
    return "en"


def set_language(lang: str):
    global _lang
    _lang = lang if lang in SUPPORTED else "en"


def get_language() -> str:
    return _lang


def t(key: str, **kwargs):
    value = STRINGS[key][_lang]
    return value.format(**kwargs) if kwargs else value
