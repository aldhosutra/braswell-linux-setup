"""Report only: using another computer's keyboard and mouse is a personal choice and needs its name."""
import os
import common as c


def check():
    if not os.path.exists(c.P("/usr/bin/deskflow-core")):
        return "manual", "optional: share a Mac's keyboard and mouse; install deskflow, see fixes/deskflow-link/README.md"
    return "manual", "optional: see fixes/deskflow-link/README.md"


def apply():
    raise c.Refuse("run the steps in fixes/deskflow-link/README.md yourself")


def undo():
    raise c.Refuse("run 'deskflow-link autostart off' and 'deskflow-link stop'")
