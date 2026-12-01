"""Report only: Waydroid is a choice with security trade-offs, so a person must start it."""
import os
import common as c


def check():
    if os.path.exists(c.P("/usr/bin/waydroid")):
        return "not-needed", "Waydroid is installed"
    if "sse4_2" not in c.rd("/proc/cpuinfo", "").split():
        return "not-needed", "CPU has no SSE4.2, which the Android image needs"
    return "manual", "optional Android games; see fixes/waydroid-x11/README.md"


def apply():
    raise c.Refuse("run the steps in fixes/waydroid-x11/README.md yourself")


def undo():
    raise c.Refuse("run 'sudo fixes/waydroid-x11/waydroid-setup undo'")
