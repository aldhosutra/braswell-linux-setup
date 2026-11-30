"""Keep the hardware clock in UTC where no Windows needs local time."""
import os
import common as c


def local():
    lines = c.rd("/etc/adjtime", "\n").splitlines()
    return len(lines) > 2 and lines[2].strip() == "LOCAL"


def windows():
    """Look at real disks. Firmware boot entries can be stale, so they are not used."""
    fs = c.run("lsblk", "-rno", "FSTYPE").split()
    if any(f.lower() in ("ntfs", "bitlocker") for f in fs):
        return "an NTFS or BitLocker partition is present"
    for esp in ("/boot/efi/EFI", "/efi/EFI", "/boot/EFI"):
        p = c.P(esp)
        if os.path.isdir(p):
            if any(x.lower() == "microsoft" for x in os.listdir(p)):
                return "the EFI partition has Windows boot files"
    return None


def check():
    if not local():
        return "not-needed", "hardware clock is already UTC"
    try:
        w = windows()
    except PermissionError:
        return "refused", "cannot read the EFI partition; run as root"
    if w:
        return "refused", w
    if c.run("timedatectl", "show", "-p", "NTPSynchronized", "--value", check=False).strip() != "yes":
        return "refused", "the system clock is not synchronized yet"
    return "needed", "hardware clock is in local time"


def apply():
    c.run("timedatectl", "set-local-rtc", "0")
    c.record("clock-utc", {"was": "LOCAL"})


def undo():
    if not c.recorded("clock-utc"):
        return False
    c.run("timedatectl", "set-local-rtc", "1")
    c.forget("clock-utc")
    return True
