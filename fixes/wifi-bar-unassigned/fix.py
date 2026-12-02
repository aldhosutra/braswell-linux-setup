"""Install wifi-fix, its boot service and its check timer: some BIOS boots leave the RTL8821CE card without
PCI addresses, and a check 5 minutes after boot resets the card (or reboots) until the router answers."""
import os
import common as c

HERE = os.path.dirname(os.path.realpath(__file__))
UNIT = "wifi-fix.service"
TIMER = "wifi-fix-check.timer"
CONF = "/etc/wifi-fix.conf"           # written by wifi-fix itself; the user's settings
FILES = {"wifi-fix": ("/usr/local/bin/wifi-fix", 0o755),
         "wifi-fix.service": ("/etc/systemd/system/wifi-fix.service", 0o644),
         "wifi-fix-check.service": ("/etc/systemd/system/wifi-fix-check.service", 0o644),
         "wifi-fix-check.timer": ("/etc/systemd/system/wifi-fix-check.timer", 0o644),
         "wifi-fix.desktop": ("/usr/local/share/applications/wifi-fix.desktop", 0o644)}


def ours(name):
    with open(os.path.join(HERE, name)) as f:
        return f.read()


def check():
    devs = c.pci()
    if not any(v == "0x10ec" and d == "0xc821" for _, v, d, _ in devs):
        return "not-needed", "no RTL8821CE Wi-Fi card on the PCI bus"
    if not any(v == "0x8086" and d == "0x2280" for _, v, d, _ in devs):
        return "not-needed", "not a Braswell/Cherry Trail host bridge"
    differ = [p for n, (p, _) in FILES.items() if os.path.exists(c.P(p)) and c.rd(p) != ours(n)]
    if differ and not c.recorded("wifi-bar-unassigned"):
        return "refused", "different file already there: " + ", ".join(differ)
    if not differ and all(os.path.exists(c.P(p)) for p, _ in FILES.values()) \
            and all(c.run("systemctl", "is-enabled", u, check=False).strip() == "enabled" for u in (UNIT, TIMER)):
        return "not-needed", "already installed"
    return "needed", "this card can lose its PCI addresses on some boots; installs a boot fix and a Wi-Fi check"


def apply():
    made = [p for p, _ in FILES.values() if not os.path.exists(c.P(p))]
    old = c.recorded("wifi-bar-unassigned")
    c.record("wifi-bar-unassigned", {"files": sorted(set(made) | set((old or {}).get("files", [])))})
    for n, (p, mode) in FILES.items():
        c.wr(p, ours(n), mode)
    c.run("systemctl", "daemon-reload")
    c.run("systemctl", "enable", UNIT)
    c.run("systemctl", "enable", TIMER)


def undo():
    r = c.recorded("wifi-bar-unassigned")
    if not r:
        return False
    known = {p for p, _ in FILES.values()}
    if not set(r.get("files", [])) <= known:
        raise c.Refuse("unexpected file in the record")
    c.run("systemctl", "disable", UNIT, check=False)
    c.run("systemctl", "disable", "--now", TIMER, check=False)
    c.run("systemctl", "stop", "wifi-fix-check.service", check=False)
    if "/usr/local/bin/wifi-fix" in r["files"]:       # its settings go with it
        c.rm(CONF)
    for p in r["files"]:
        c.rm(p)
    c.run("systemctl", "daemon-reload", check=False)
    c.forget("wifi-bar-unassigned")
    return True
