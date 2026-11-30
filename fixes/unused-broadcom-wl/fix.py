"""Block the Broadcom wl driver where a distro ships it and no Broadcom network device exists."""
import glob, os, re
import common as c

CONF = "/etc/modprobe.d/braswell-linux-setup-wl.conf"


def check():
    net = [x for x in c.pci() if x[0].startswith("0x02")]
    if any(v == "0x14e4" for _, v, _, _ in net):
        return "refused", "a Broadcom network device is present"
    if any(drv == "wl" for *_, drv in net):
        return "refused", "a device is using wl"
    k = os.uname().release
    if not glob.glob(c.P("/lib/modules/%s/**/wl.ko*" % k), recursive=True):
        return "not-needed", "wl is not installed"
    for d in ("/etc/modprobe.d", "/run/modprobe.d", "/usr/lib/modprobe.d", "/lib/modprobe.d"):
        for f in glob.glob(c.P(d + "/*.conf")):
            with open(f, errors="replace") as h:
                if re.search(r"^\s*blacklist\s+wl\s*$", h.read(), re.M):
                    return "not-needed", "already blocked"
    if not any(cl.startswith("0x0280") and drv for cl, _, _, drv in net):
        return "refused", "no working PCI Wi-Fi driver seen, so wl might matter"
    return "needed", "wl loads without any Broadcom device"


def rebuild():
    c.run("update-initramfs", "-u", "-k", "all")


def apply():
    c.wr(CONF, "# braswell-linux-setup: no Broadcom device here\nblacklist wl\n")
    try:
        rebuild()
    except c.Refuse:
        c.rm(CONF)
        raise
    c.record("unused-broadcom-wl", {"conf": CONF})


def undo():
    if not c.recorded("unused-broadcom-wl"):
        return False
    c.rm(CONF)
    rebuild()
    c.forget("unused-broadcom-wl")
    return True
