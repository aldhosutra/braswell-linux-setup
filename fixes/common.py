"""Shared helpers. Standard library only."""
import glob, json, os, re, subprocess

ROOT = "/"                                # overridden by the tests
STATE = "/var/lib/braswell-linux-setup"


class Refuse(Exception):
    pass


def P(p):
    return os.path.join(ROOT, p.lstrip("/"))


def rd(p, default=None):
    try:
        with open(P(p)) as f:
            return f.read()
    except OSError:
        if default is None:
            raise
        return default


def wr(p, text, mode=0o644):
    p = P(p)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + ".tmp", "w") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    os.chmod(p + ".tmp", mode)
    os.replace(p + ".tmp", p)


def rm(p):
    try:
        os.remove(P(p))
    except FileNotFoundError:
        pass


def run(*cmd, check=True):
    try:
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    except FileNotFoundError:
        if check:
            raise Refuse("missing tool: " + cmd[0])
        return ""
    if check and r.returncode:
        raise Refuse("command failed: %s\n%s" % (" ".join(cmd), r.stdout))
    return r.stdout


def record(name, data):
    wr("%s/%s.json" % (STATE, name), json.dumps(data, sort_keys=True) + "\n")


def recorded(name):
    try:
        return json.loads(rd("%s/%s.json" % (STATE, name)))
    except (OSError, ValueError):
        return None


def forget(name):
    rm("%s/%s.json" % (STATE, name))


def pci():
    """[(class, vendor, device, driver)] for every PCI device."""
    out = []
    for d in sorted(glob.glob(P("/sys/bus/pci/devices/*"))):
        try:
            v = [open_read(os.path.join(d, f)) for f in ("class", "vendor", "device")]
        except OSError:
            continue
        link = os.path.join(d, "driver")
        out.append((*v, os.path.basename(os.readlink(link)) if os.path.islink(link) else ""))
    return out


def open_read(p):
    with open(p) as f:
        return f.read().strip()


def disks():
    """Physical disks, without virtual devices and eMMC boot areas."""
    base = P("/sys/block")
    return [d for d in sorted(os.listdir(base))
            if not re.match(r"(loop|ram|zram|dm-|md|sr|fd|nbd)", d) and not re.match(r"mmcblk\d+(boot|rpmb)", d)]


def report():
    print("kernel       ", os.uname().release)
    print("os           ", (re.findall(r'^PRETTY_NAME="?([^"\n]*)', rd("/etc/os-release", ""), re.M) or ["?"])[0])
    for c, v, d, drv in pci():
        if c.startswith(("0x03", "0x02", "0x0403")):
            print("pci          ", {"0x03": "graphics", "0x02": "network", "0x04": "audio"}[c[:4]],
                  v[2:] + ":" + d[2:], drv or "NO DRIVER")
    for s in sorted(glob.glob(P("/sys/class/drm/card*-*/status"))):
        if open_read(s) == "connected":
            print("display      ", os.path.basename(os.path.dirname(s)), "connected")
    print("disks        ", " ".join(disks()) or "none")
    print("nomodeset    ", "yes" if "nomodeset" in rd("/proc/cmdline").split() else "no")
    print("bluetooth    ", "adapter found" if glob.glob(P("/sys/class/bluetooth/hci*")) else "no adapter")
    print("failed units ", len(run("systemctl", "--failed", "--no-legend", "--plain", check=False).splitlines()))
    print("clock synced ", run("timedatectl", "show", "-p", "NTPSynchronized", "--value", check=False).strip() or "?")
