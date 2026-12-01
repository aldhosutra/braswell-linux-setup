"""Report only: the pad is indistinguishable from a real Xbox pad, so a person must say it is a GP200."""
import glob, os
import common as c


def check():
    if not glob.glob(c.P("/sys/class/bluetooth/hci*")):
        return "not-needed", "no Bluetooth adapter"
    if os.path.exists(c.P("/usr/local/bin/gamepad-fix")):
        return "not-needed", "gamepad-fix is installed"
    return "manual", "only for a NYK Rogue GP200; see fixes/gp200-gamepad/README.md"


def apply():
    raise c.Refuse("run the steps in fixes/gp200-gamepad/README.md yourself")


def undo():
    raise c.Refuse("run 'sudo fixes/gp200-gamepad/gp200-setup undo'")
