"""A via (`docker exec <c>`, `ssh <host>`) is a program found on PATH, and the panel is an app started without the shell's PATH:
chat, typing and Terminal for a machine floor failed there while the same commands worked in a terminal (FA-087)."""
import os

EXTRA = ("/usr/local/bin", "/opt/homebrew/bin", "/Applications/Docker.app/Contents/Resources/bin", "/usr/bin", "/bin")


def extended(path):
    """PATH with the places docker and ssh live added at the end, none twice."""
    parts = [p for p in (path or "").split(":") if p]
    return ":".join(parts + [p for p in EXTRA if p not in parts])


def fix():
    """Extends this process's PATH, so the vias it runs are found."""
    os.environ["PATH"] = extended(os.environ.get("PATH", ""))
