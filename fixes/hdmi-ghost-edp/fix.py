"""Report only: this fix needs reboots and human eyes, so setup never applies it itself."""
import glob, importlib.machinery, importlib.util, os
import common as c

TOOL = os.path.join(os.path.dirname(os.path.realpath(__file__)), "braswell-hdmi-fix")


def tool():
    l = importlib.machinery.SourceFileLoader("hdmi_tool", TOOL)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader("hdmi_tool", l))
    l.exec_module(m)
    m.ROOT = c.ROOT
    return m


def check():
    t = tool()
    bad = t.hardware_problems()
    if bad:
        return "not-needed", "; ".join(bad)
    args = t.cmdline()
    if t.OPT in args:
        return "not-needed", "fix is active"
    if t.other_override(args):
        return "not-needed", "another VBT override is already active"
    if "nomodeset" not in args:
        for s in glob.glob(c.P("/sys/class/drm/card*-HDMI-*/status")):
            if c.open_read(s) == "connected" and c.open_read(s[:-6] + "enabled") == "enabled":
                return "not-needed", "HDMI works without nomodeset"
    return "manual", "possible; follow fixes/hdmi-ghost-edp/README.md"


def apply():
    raise c.Refuse("run the steps in fixes/hdmi-ghost-edp/README.md yourself")


def undo():
    raise c.Refuse("run 'sudo fixes/hdmi-ghost-edp/braswell-hdmi-fix undo'")
