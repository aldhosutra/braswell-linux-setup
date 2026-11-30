"""Turn off the SMART service where every disk is eMMC/SD, which has no SMART."""
import common as c

UNITS = ("smartmontools.service", "smartd.service")


def enabled():
    for u in UNITS:
        if c.run("systemctl", "is-enabled", u, check=False).strip() == "enabled":
            return u
    return None


def check():
    d = c.disks()
    if not d:
        return "refused", "no disks found"
    other = [x for x in d if not x.startswith("mmcblk")]
    if other:
        return "not-needed", "other disks present: " + " ".join(other)
    u = enabled()
    return ("needed", u + " has nothing to monitor") if u else ("not-needed", "service is not enabled")


def apply():
    u = enabled()
    c.run("systemctl", "disable", "--now", u)
    c.run("systemctl", "reset-failed", u, check=False)
    c.record("smart-without-drives", {"unit": u})


def undo():
    r = c.recorded("smart-without-drives")
    if not r:
        return False
    if r.get("unit") not in UNITS:
        raise c.Refuse("unexpected unit in the record")
    c.run("systemctl", "enable", r["unit"])
    c.forget("smart-without-drives")
    return True
