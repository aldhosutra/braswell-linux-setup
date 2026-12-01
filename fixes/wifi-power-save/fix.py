"""Turn off NetworkManager Wi-Fi power saving on the RTL8821CE, which logs constant LPS errors with it on."""
import glob, os, re
import common as c

CONF = "/etc/NetworkManager/conf.d/braswell-linux-setup-wifi-powersave.conf"
TEXT = ("# braswell-linux-setup: rtw_8821ce logs constant \"failed to leave lps state\" errors otherwise. 2 = off.\n"
        "[connection]\nwifi.powersave=2\n")


def check():
    if not any(v == "0x10ec" and d == "0xc821" for _, v, d, _ in c.pci()):
        return "not-needed", "no RTL8821CE Wi-Fi card"
    if not os.path.isdir(c.P("/etc/NetworkManager")):
        return "not-needed", "NetworkManager is not used"
    for f in sorted(glob.glob(c.P("/etc/NetworkManager/conf.d/*.conf"))):
        with open(f, errors="replace") as h:
            m = re.search(r"^\s*wifi\.powersave\s*=\s*(\d+)", h.read(), re.M)
        if m and m.group(1) == "2":
            return "not-needed", "already off"
        if m:
            return "refused", "wifi.powersave is set to something else in " + os.path.basename(f)
    return "needed", "Wi-Fi power saving is not turned off"


def apply():
    c.wr(CONF, TEXT)
    c.record("wifi-power-save", {"conf": CONF})
    c.run("nmcli", "general", "reload", "conf", check=False)


def undo():
    if not c.recorded("wifi-power-save"):
        return False
    c.rm(CONF)
    c.run("nmcli", "general", "reload", "conf", check=False)
    c.forget("wifi-power-save")
    return True
