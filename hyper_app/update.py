"""
update.py — pull the latest version straight from GitHub.

    hyper update          (from the shell)
    [U] Update app        (from the menu)

Your data (~/.workout_data.json) lives outside the app, so updating never
touches it.
"""
import os
import subprocess
import sys

REPO = "Nabil-Islam/hyper-app"
URL = f"https://github.com/{REPO}/archive/refs/heads/main.zip"


def _pip(*extra):
    cmd = [sys.executable, "-m", "pip", "install", "--upgrade", "--force-reinstall",
           "--no-deps", "--no-cache-dir", "--quiet", *extra, URL]
    return subprocess.call(cmd)


def run_update(restart=True):
    from . import __version__ as before
    print(f"\n  Updating from github.com/{REPO} …  (current v{before})")
    code = _pip()
    if code != 0:
        # Some Pythons refuse to install outside a venv without this flag.
        code = _pip("--break-system-packages")
    if code != 0:
        print("  ✗ Update failed — check your internet connection and try again.")
        return False
    print("  ✓ Updated. Restarting…\n")
    if restart:
        os.execv(sys.executable, [sys.executable, "-m", "hyper_app"])
    return True
