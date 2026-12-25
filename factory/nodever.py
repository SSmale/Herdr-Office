"""Whether the `node` on PATH can run the panel's node tests (18 or newer)."""
import re
import shutil
import subprocess

MIN = 18


def major(text):
    m = re.match(r"\s*v?(\d+)\.", text or "")
    return int(m.group(1)) if m else 0


def usable():
    node = shutil.which("node")
    if not node:
        return False
    try:
        return major(subprocess.run([node, "-v"], capture_output=True, text=True, timeout=10).stdout) >= MIN
    except (OSError, subprocess.SubprocessError):
        return False


REASON = f"node {MIN} or newer is not on PATH (check.sh puts the newest ~/.nvm node first; install one with nvm)"
