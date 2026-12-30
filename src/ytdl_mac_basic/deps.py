"""System dependency checks (ffmpeg, ffprobe, JavaScript runtime).

They are never installed by the tool: it checks at startup that they actually
run, and explains how to install them otherwise.
"""

import shutil
import subprocess

from .i18n import t


def js_runtimes() -> dict:
    """YouTube now requires a JavaScript runtime: enable every one that is installed."""
    found = {name: {} for name in ("deno", "node", "bun") if shutil.which(name)}
    return found or {"deno": {}}


# (accepted executables, i18n key for its role, Homebrew install command)
SYSTEM_DEPS = [
    (("ffmpeg",), "dep_ffmpeg", "brew install ffmpeg"),
    (("ffprobe",), "dep_ffprobe", "brew install ffmpeg"),
    (("deno", "node", "bun"), "dep_js", "brew install deno"),
]


def _runs(exe: str) -> bool:
    """True if the executable actually runs (not just present on PATH)."""
    for flag in ("-version", "--version"):
        try:
            if subprocess.run([exe, flag], capture_output=True, timeout=15).returncode == 0:
                return True
        except Exception:
            return False
    return False


def check_system_deps() -> list:
    """Return [(display name, working executable or None, role, install hint)]."""
    report = []
    for exes, role_key, install_cmd in SYSTEM_DEPS:
        found = next((e for e in exes if shutil.which(e) and _runs(e)), None)
        broken = next((e for e in exes if shutil.which(e) and not _runs(e)), None)
        hint = t("dep_broken", exe=broken) if found is None and broken else install_cmd
        report.append((" / ".join(exes), found, t(role_key), hint))
    return report


def print_deps_report(report) -> bool:
    print(t("dep_header"))
    for name, found, role, hint in report:
        if found:
            print(f"  ✓ {name:<18} {role}  ({shutil.which(found)})")
        else:
            print(f"  ✗ {name:<18} {role}\n      → {hint}")
    ok = all(found for _, found, _, _ in report)
    print(t("dep_ok") if ok else t("dep_missing"))
    return ok
