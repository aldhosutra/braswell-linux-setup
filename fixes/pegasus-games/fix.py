"""Report only: emulators and a game launcher are a personal choice, installed per user."""
import common as c


def check():
    return "manual", "optional: emulators, Pegasus launcher, automatic artwork; see fixes/pegasus-games/README.md"


def apply():
    raise c.Refuse("run 'fixes/pegasus-games/pegasus-setup install' as your own user (no sudo)")


def undo():
    raise c.Refuse("run 'fixes/pegasus-games/pegasus-setup undo' as your own user")
