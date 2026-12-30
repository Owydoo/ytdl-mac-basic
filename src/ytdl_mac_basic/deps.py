"""Dependency checks.

System dependencies (ffmpeg, ffprobe, JavaScript runtime) are never installed
by the tool: it checks at startup that they actually run, and explains how to
install them otherwise. Python dependencies (yt-dlp, yt-dlp-ejs) are installed
by uv; they are checked too, since a broken or old install is a common cause
of failures.
"""

import datetime
import functools
import importlib.metadata
import re
import shutil
import subprocess
from dataclasses import dataclass

from .i18n import t


@dataclass
class DepStatus:
    name: str         # displayed name, e.g. "ffmpeg" or "deno / node / bun"
    role: str         # what it is used for
    ok: bool
    detail: str = ""  # path / version when ok, the problem otherwise
    hint: str = ""    # how to fix it when not ok
    group: str = "system"  # "system" or "python"


def _runs(exe: str) -> bool:
    """True if the executable actually runs (not just present on PATH)."""
    for flag in ("-version", "--version"):
        try:
            if subprocess.run([exe, flag], capture_output=True, timeout=15).returncode == 0:
                return True
        except Exception:
            return False
    return False


# --------------------------------------------------------------------------- #
#  JavaScript runtime
# --------------------------------------------------------------------------- #

JS_RUNTIMES = ("deno", "node", "bun")
# Minimum versions yt-dlp accepts, used only if its own detection is unavailable.
FALLBACK_MIN_VERSIONS = {"deno": (2, 3, 0), "node": (22, 0, 0), "bun": (1, 2, 11)}


@dataclass(frozen=True)
class JsRuntimeInfo:
    name: str
    path: str
    version: str
    supported: bool
    min_version: tuple


def _version_tuple(text: str) -> tuple:
    match = re.search(r"(\d+(?:\.\d+)*)", text)
    return tuple(int(x) for x in match.group(1).split(".")) if match else ()


def _detect_with_ytdlp() -> list:
    """Ask yt-dlp itself, so the minimum versions stay in sync with it.
    Uses a private yt-dlp module: any failure falls back to our own detection."""
    from yt_dlp.utils import _jsruntime as jsr
    classes = {"deno": jsr.DenoJsRuntime, "node": jsr.NodeJsRuntime, "bun": jsr.BunJsRuntime}
    found = []
    for name in JS_RUNTIMES:
        if not shutil.which(name):
            continue
        info = classes[name]().info
        if info:
            found.append(JsRuntimeInfo(name, shutil.which(name), info.version,
                                       bool(info.supported), classes[name].MIN_SUPPORTED_VERSION))
    return found


def _detect_fallback() -> list:
    found = []
    for name in JS_RUNTIMES:
        path = shutil.which(name)
        if not path:
            continue
        try:
            out = subprocess.run([path, "--version"], capture_output=True, text=True,
                                 timeout=15).stdout
        except Exception:
            continue
        version = _version_tuple(out)
        if version:
            minimum = FALLBACK_MIN_VERSIONS[name]
            found.append(JsRuntimeInfo(name, path, ".".join(map(str, version)),
                                       version >= minimum, minimum))
    return found


@functools.lru_cache(maxsize=1)
def detect_js_runtimes() -> tuple:
    """Installed JavaScript runtimes that answer --version, supported or not."""
    try:
        return tuple(_detect_with_ytdlp())
    except Exception:
        return tuple(_detect_fallback())


def js_runtimes() -> dict:
    """yt-dlp option: enable every supported runtime that is installed."""
    supported = {r.name: {} for r in detect_js_runtimes() if r.supported}
    return supported or {"deno": {}}


def _check_js() -> DepStatus:
    name, role = " / ".join(JS_RUNTIMES), t("dep_js")
    runtimes = detect_js_runtimes()
    good = [r for r in runtimes if r.supported]
    if good:
        r = good[0]
        return DepStatus(name, role, True, f"{r.name} {r.version}  ({r.path})")
    if runtimes:
        r = runtimes[0]
        minimum = ".".join(map(str, r.min_version))
        return DepStatus(name, role, False,
                         t("dep_too_old", exe=r.name, version=r.version, min=minimum),
                         t("dep_too_old_hint", exe=r.name, min=minimum))
    broken = next((e for e in JS_RUNTIMES if shutil.which(e)), None)
    if broken:
        return DepStatus(name, role, False, hint=t("dep_broken", exe=broken))
    return DepStatus(name, role, False, hint="brew install deno")


# --------------------------------------------------------------------------- #
#  yt-dlp freshness
# --------------------------------------------------------------------------- #

# YouTube changes often and old yt-dlp releases stop working: past this age,
# suggest an update whenever something fails.
STALE_AFTER_DAYS = 60
UPGRADE_CMD = "uv tool upgrade ytdl-mac-basic"
REINSTALL_CMD = "uv tool install --reinstall git+https://github.com/Owydoo/ytdl-mac-basic"


def ytdlp_version() -> str:
    try:
        from yt_dlp.version import __version__
        return __version__
    except Exception:
        return "?"


def ytdlp_age_days(today=None):
    """yt-dlp versions are release dates (YYYY.MM.DD[.N]): return the age in days,
    or None if the version cannot be parsed."""
    try:
        y, m, d = (int(x) for x in ytdlp_version().split(".")[:3])
        released = datetime.date(y, m, d)
    except Exception:
        return None
    return ((today or datetime.date.today()) - released).days


def stale_ytdlp_hint(today=None):
    """Advice to update yt-dlp when it is old, else None."""
    age = ytdlp_age_days(today)
    if age is None or age <= STALE_AFTER_DAYS:
        return None
    return t("ytdlp_stale", version=ytdlp_version(), days=age, cmd=UPGRADE_CMD)


# --------------------------------------------------------------------------- #
#  Report
# --------------------------------------------------------------------------- #

def _check_binary(exe: str, role_key: str, install_cmd: str) -> DepStatus:
    path = shutil.which(exe)
    if path and _runs(exe):
        return DepStatus(exe, t(role_key), True, f"({path})")
    hint = t("dep_broken", exe=exe) if path else install_cmd
    return DepStatus(exe, t(role_key), False, hint=hint)


def _package_version(name: str):
    try:
        return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return None


def check_python_deps() -> list:
    deps = []
    version = _package_version("yt-dlp")
    age = ytdlp_age_days()
    if version:
        detail = version + (f"  ({t('dep_age', days=age)})" if age is not None else "")
        deps.append(DepStatus("yt-dlp", t("dep_ytdlp"), True, detail, group="python"))
    else:
        deps.append(DepStatus("yt-dlp", t("dep_ytdlp"), False, hint=REINSTALL_CMD,
                              group="python"))
    ejs = _package_version("yt-dlp-ejs")
    deps.append(DepStatus("yt-dlp-ejs", t("dep_ejs"), bool(ejs), ejs or "",
                          "" if ejs else REINSTALL_CMD, group="python"))
    return deps


def check_deps() -> list:
    return [
        _check_binary("ffmpeg", "dep_ffmpeg", "brew install ffmpeg"),
        _check_binary("ffprobe", "dep_ffprobe", "brew install ffmpeg"),
        _check_js(),
        *check_python_deps(),
    ]


def all_ok(report) -> bool:
    return all(d.ok for d in report)


def print_deps_report(report) -> bool:
    for group, header in (("system", "dep_header"), ("python", "dep_header_python")):
        print(t(header))
        for d in (d for d in report if d.group == group):
            _print_dep(d)
        if group == "system":
            print()
    ok = all_ok(report)
    print(t("dep_ok") if ok else t("dep_missing"))
    stale = stale_ytdlp_hint()
    if stale:
        print("\n⚠ " + stale)
    return ok


def _print_dep(d: DepStatus):
    if d.ok:
        print(f"  ✓ {d.name:<18} {d.role}  {d.detail}")
    else:
        print(f"  ✗ {d.name:<18} {d.role}")
        if d.detail:
            print(f"      {d.detail}")
        print(f"      → {d.hint}")
