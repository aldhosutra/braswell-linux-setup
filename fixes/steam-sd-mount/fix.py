"""Mount an ext4 card labelled SteamSD at /mnt/steam-sd. Never formats anything."""
import os, re
import common as c

LABEL, MNT = "SteamSD", "/mnt/steam-sd"
LINE = "LABEL=%s %s ext4 noatime,nofail,users,exec,x-systemd.device-timeout=10s,x-gvfs-show 0 2" % (LABEL, MNT)


def cards():
    """[fstype] of every partition with our label (labels cannot contain the key=\"value\" quotes here)."""
    out = c.run("lsblk", "-Pno", "LABEL,FSTYPE")
    return [m.group(1) for m in re.finditer(r'^LABEL="%s" FSTYPE="([^"]*)"' % LABEL, out, re.M)]


def mounted_by_fstab():
    for line in c.rd("/etc/fstab").splitlines():
        f = line.split()
        if len(f) > 1 and not f[0].startswith("#") and f[1] == MNT:
            return True
    return False


def check():
    if mounted_by_fstab():
        return "not-needed", "fstab already mounts " + MNT
    found = cards()
    if not found:
        return "not-needed", "no partition labelled " + LABEL
    if found != ["ext4"]:
        return "refused", "expected exactly one ext4 partition labelled %s, found: %s" % (LABEL, " ".join(found))
    return "needed", "the %s card is not in fstab" % LABEL


def apply():
    text = c.rd("/etc/fstab")
    if text and not text.endswith("\n"):
        text += "\n"
    os.makedirs(c.P(MNT), exist_ok=True)
    c.record("steam-sd-mount", {"line": LINE})
    c.wr("/etc/fstab", text + LINE + "\n")
    c.run("systemctl", "daemon-reload", check=False)
    c.run("mount", MNT, check=False)


def undo():
    if not c.recorded("steam-sd-mount"):
        return False
    c.wr("/etc/fstab", "".join(l + "\n" for l in c.rd("/etc/fstab").splitlines() if l != LINE))
    c.run("systemctl", "daemon-reload", check=False)
    c.forget("steam-sd-mount")
    return True
