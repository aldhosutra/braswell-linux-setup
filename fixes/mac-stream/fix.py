"""Report only: streaming a Mac's screen to this PC is a personal choice and needs the Mac's side too."""
import os
import common as c

APP = "com.moonlight_stream.Moonlight"


def installed():
    home = os.environ.get("HOME", "")
    return any(os.path.isdir(c.P(p)) for p in (
        "/var/lib/flatpak/app/" + APP,
        os.path.join(home, ".local/share/flatpak/app", APP) if home else "/nonexistent"))


def check():
    if not installed():
        return "manual", "optional: show a Mac's screen on this PC with Moonlight; see fixes/mac-stream/README.md"
    return "manual", "optional: see fixes/mac-stream/README.md"


def apply():
    raise c.Refuse("run the steps in fixes/mac-stream/README.md yourself")


def undo():
    raise c.Refuse("see 'Removing it' in fixes/mac-stream/README.md")
