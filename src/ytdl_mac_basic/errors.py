"""Turn known yt-dlp error messages into short, actionable advice."""

from .deps import UPGRADE_CMD
from .i18n import t

# (substrings to look for in the lower-cased error, i18n key, can a yt-dlp update help?)
# Order matters: the first match wins.
KNOWN_ERRORS = [
    (("confirm your age", "age-restricted", "inappropriate for some users"), "err_age", False),
    (("private video", "video unavailable", "this video is unavailable",
      "has been removed", "not available in your country", "members-only",
      "join this channel"), "err_unavailable", False),
    (("unsupported url", "is not a valid url"), "err_bad_url", False),
    (("no space left",), "err_disk_full", False),
    (("ffmpeg", "ffprobe", "postprocessing"), "err_ffmpeg", False),
    (("javascript runtime", "n challenge", "nsig", "signature",
      "requested format is not available", "only images are available"), "err_formats", True),
    (("sign in to confirm", "not a bot"), "err_bot", True),
    (("http error 403", "forbidden"), "err_forbidden", True),
    (("unable to download webpage", "urlopen error", "name resolution",
      "nodename nor servname", "timed out", "connection reset",
      "network is unreachable"), "err_network", False),
]


def explain_error(message: str):
    """Return (advice or None, whether updating yt-dlp may help)."""
    lower = (message or "").lower()
    for needles, key, update_helps in KNOWN_ERRORS:
        if any(n in lower for n in needles):
            return t(key, cmd=UPGRADE_CMD), update_helps
    return None, True  # unknown error: an outdated yt-dlp is the usual suspect
