import importlib.util, os, subprocess, sys, tempfile, time, unittest

sys.dont_write_bytecode = True
TOP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(TOP, path))
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


c = load("fixes/common.py", "common")
wl = load("fixes/unused-broadcom-wl/fix.py", "fwl")
smart = load("fixes/smart-without-drives/fix.py", "fsmart")
clock = load("fixes/clock-utc/fix.py", "fclock")
bar = load("fixes/wifi-bar-unassigned/fix.py", "fbar")
ps = load("fixes/wifi-power-save/fix.py", "fps")
sd = load("fixes/steam-sd-mount/fix.py", "fsd")
pad = load("fixes/gp200-gamepad/fix.py", "fpad")
way = load("fixes/waydroid-x11/fix.py", "fway")
hdmi = load("fixes/hdmi-ghost-edp/fix.py", "fhdmi")
desk = load("fixes/deskflow-link/fix.py", "fdesk")
vnc = load("fixes/vnc-tailscale/fix.py", "fvnc")
peg = load("fixes/pegasus-games/fix.py", "fpeg")
mac = load("fixes/mac-stream/fix.py", "fmac")


class Base(unittest.TestCase):
    def setUp(self):
        c.ROOT = self.r = tempfile.mkdtemp()
        self.calls, self.replies, self.fail = [], {}, set()
        self.real = c.run
        c.run = self.fake

    def tearDown(self):
        c.run, c.ROOT = self.real, "/"

    def fake(self, *cmd, check=True):
        self.calls.append(" ".join(cmd))
        if check and cmd[0] in self.fail:
            raise c.Refuse("failed")
        return next((v for k, v in self.replies.items() if " ".join(cmd).startswith(k)), "")

    def w(self, p, t=""):
        c.wr(p, t)

    def dev(self, slot, cls, vendor, device, drv=None):
        b = "/sys/bus/pci/devices/%s/" % slot
        for f, v in (("class", cls), ("vendor", vendor), ("device", device)):
            self.w(b + f, v + "\n")
        if drv and not os.path.islink(c.P(b + "driver")):
            os.symlink("/x/" + drv, c.P(b + "driver"))

    def st(self, m):
        return m.check()[0]


class Wl(Base):
    def box(self, vendor="0x10ec", drv="rtw_8821ce"):
        self.dev("a", "0x028000", vendor, "0xc821", drv)
        self.w("/lib/modules/%s/updates/dkms/wl.ko.xz" % os.uname().release)

    def test_cycle(self):
        self.box()
        self.assertEqual(self.st(wl), "needed")
        wl.apply()
        self.assertEqual(self.st(wl), "not-needed")
        self.assertTrue(wl.undo())
        self.assertEqual(self.st(wl), "needed")
        self.assertFalse(wl.undo())

    def test_failed_rebuild_leaves_nothing(self):
        self.box()
        self.fail.add("update-initramfs")
        with self.assertRaises(c.Refuse):
            wl.apply()
        self.assertFalse(os.path.exists(c.P(wl.CONF)))
        self.assertIsNone(c.recorded("unused-broadcom-wl"))

    def test_refusals(self):
        self.box(vendor="0x14e4")
        self.assertEqual(self.st(wl), "refused")

    def test_in_use(self):
        self.box(drv="wl")
        self.assertEqual(self.st(wl), "refused")

    def test_no_working_wifi(self):
        self.box(drv=None)
        self.assertEqual(self.st(wl), "refused")

    def test_not_installed_and_foreign_block(self):
        self.dev("a", "0x028000", "0x10ec", "0xc821", "rtw_8821ce")
        self.assertEqual(self.st(wl), "not-needed")
        self.w("/lib/modules/%s/wl.ko" % os.uname().release)
        self.w("/etc/modprobe.d/mine.conf", "blacklist wl\n")
        self.assertEqual(self.st(wl), "not-needed")
        self.assertFalse(wl.undo())


class Smart(Base):
    def test_emmc_only(self):
        for d in ("mmcblk0", "mmcblk0boot0", "loop0", "zram0"):
            self.w("/sys/block/%s/x" % d)
        self.replies["systemctl is-enabled smartmontools"] = "enabled\n"
        self.assertEqual(self.st(smart), "needed")
        smart.apply()
        self.assertIn("systemctl disable --now smartmontools.service", self.calls)
        self.assertTrue(smart.undo())
        self.assertIn("systemctl enable smartmontools.service", self.calls)

    def test_real_disk(self):
        self.w("/sys/block/mmcblk0/x")
        self.w("/sys/block/sda/x")
        self.replies["systemctl is-enabled"] = "enabled\n"
        self.assertEqual(self.st(smart), "not-needed")

    def test_forged_record(self):
        c.record("smart-without-drives", {"unit": "evil.service"})
        with self.assertRaises(c.Refuse):
            smart.undo()


class Clock(Base):
    def box(self, mode="LOCAL", fs="vfat\next4\n", sync="yes\n"):
        self.w("/etc/adjtime", "0.0 0 0.0\n0\n%s\n" % mode)
        self.replies.update({"lsblk": fs, "timedatectl show": sync})

    def test_needed_and_undo(self):
        self.box()
        self.assertEqual(self.st(clock), "needed")
        clock.apply()
        self.assertTrue(clock.undo())
        self.assertIn("timedatectl set-local-rtc 1", self.calls)

    def test_others(self):
        self.box(mode="UTC")
        self.assertEqual(self.st(clock), "not-needed")
        self.box(fs="ntfs\n")
        self.assertEqual(self.st(clock), "refused")
        self.box(fs="BitLocker\n")
        self.assertEqual(self.st(clock), "refused")
        self.box(sync="no\n")
        self.assertEqual(self.st(clock), "refused")

    def test_esp_files_count_but_not_missing_ones(self):
        self.box()
        self.w("/boot/efi/EFI/Microsoft/x")
        self.assertEqual(self.st(clock), "refused")


class Hdmi(Base):
    def box(self, cmdline, dev="0x22b1", hdmi_on=False):
        self.dev("g", "0x030000", "0x8086", dev, "i915")
        self.w("/sys/class/dmi/id/chassis_type", "3\n")
        self.w("/proc/cmdline", cmdline + "\n")
        if hdmi_on:
            self.w("/sys/class/drm/card0-HDMI-A-2/status", "connected\n")
            self.w("/sys/class/drm/card0-HDMI-A-2/enabled", "enabled\n")

    def test_states(self):
        self.box("quiet nomodeset")
        self.assertEqual(self.st(hdmi), "manual")
        self.box("quiet", hdmi_on=True)
        self.assertEqual(self.st(hdmi), "not-needed")

    def test_override(self):
        self.box("i915.vbt_firmware=i915/x.bin")
        self.assertEqual(self.st(hdmi), "not-needed")

    def test_other_gpu_and_never_automatic(self):
        self.box("nomodeset", dev="0x5a84")
        self.assertEqual(self.st(hdmi), "not-needed")
        with self.assertRaises(c.Refuse):
            hdmi.apply()


class WifiBar(Base):
    def box(self, bridge="0x2280"):
        self.dev("h", "0x060000", "0x8086", bridge)
        self.dev("w", "0x028000", "0x10ec", "0xc821")          # no driver: the faulty state

    def test_cycle(self):
        self.box()
        self.assertEqual(self.st(bar), "needed")
        bar.apply()
        self.replies["systemctl is-enabled"] = "enabled\n"
        self.assertEqual(self.st(bar), "not-needed")
        self.assertTrue(os.access(c.P("/usr/local/bin/wifi-fix"), os.X_OK))
        self.assertTrue(os.path.exists(c.P("/etc/systemd/system/wifi-fix-check.timer")))
        self.assertIn("systemctl enable wifi-fix-check.timer", self.calls)
        self.w("/etc/wifi-fix.conf", "auto-reboot=off\n")
        self.assertTrue(bar.undo())
        self.assertFalse(os.path.exists(c.P("/usr/local/bin/wifi-fix")))
        self.assertFalse(os.path.exists(c.P("/etc/systemd/system/wifi-fix-check.timer")))
        self.assertFalse(os.path.exists(c.P("/etc/wifi-fix.conf")))
        self.assertFalse(bar.undo())

    def test_other_hardware_and_foreign_file(self):
        self.assertEqual(self.st(bar), "not-needed")
        self.box(bridge="0x1234")
        self.assertEqual(self.st(bar), "not-needed")
        self.dev("h", "0x060000", "0x8086", "0x2280")
        self.w("/usr/local/bin/wifi-fix", "mine")
        self.assertEqual(self.st(bar), "refused")

    def test_forged_record(self):
        c.record("wifi-bar-unassigned", {"files": ["/etc/passwd"]})
        with self.assertRaises(c.Refuse):
            bar.undo()

    def test_undo_keeps_files_it_did_not_create(self):
        self.box()
        self.w("/usr/local/bin/wifi-fix", bar.ours("wifi-fix"))
        bar.apply()
        bar.undo()
        self.assertTrue(os.path.exists(c.P("/usr/local/bin/wifi-fix")))


class PowerSave(Base):
    def test_cycle(self):
        self.dev("w", "0x028000", "0x10ec", "0xc821", "rtw_8821ce")
        self.assertEqual(self.st(ps), "not-needed")
        self.w("/etc/NetworkManager/conf.d/x.conf", "[device]\n")
        self.assertEqual(self.st(ps), "needed")
        ps.apply()
        self.assertEqual(self.st(ps), "not-needed")
        self.assertTrue(ps.undo())
        self.w("/etc/NetworkManager/conf.d/x.conf", "[connection]\nwifi.powersave=3\n")
        self.assertEqual(self.st(ps), "refused")


class SteamSd(Base):
    def box(self, *parts):
        self.w("/etc/fstab", "UUID=a / ext4 noatime 1 1")
        self.replies["lsblk"] = "".join('LABEL="%s" FSTYPE="%s"\n' % p for p in parts)

    def test_cycle_restores_fstab(self):
        self.box(("root", "ext4"), ("SteamSD", "ext4"))
        self.assertEqual(self.st(sd), "needed")
        sd.apply()
        self.assertEqual(self.st(sd), "not-needed")
        self.assertEqual(c.rd("/etc/fstab"), "UUID=a / ext4 noatime 1 1\n" + sd.LINE + "\n")
        self.assertTrue(sd.undo())
        self.assertEqual(c.rd("/etc/fstab"), "UUID=a / ext4 noatime 1 1\n")

    def test_others(self):
        self.box(("root", "ext4"))
        self.assertEqual(self.st(sd), "not-needed")
        self.box(("SteamSD", "exfat"))
        self.assertEqual(self.st(sd), "refused")
        self.box(("SteamSD", "ext4"), ("SteamSD", "ext4"))
        self.assertEqual(self.st(sd), "refused")


class Pad(Base):
    MAC = "AA:BB:CC:DD:EE:FF"

    def tool(self):
        import importlib.machinery
        path = os.path.join(TOP, "fixes/gp200-gamepad/gp200-setup")
        l = importlib.machinery.SourceFileLoader("gp200", path)
        m = importlib.util.module_from_spec(importlib.util.spec_from_loader("gp200", l))
        l.exec_module(m)
        self.addCleanup(sys.modules.__setitem__, "common", c)
        m.c = c
        return m

    def test_never_automatic(self):
        self.assertEqual(self.st(pad), "not-needed")
        self.w("/sys/class/bluetooth/hci0/x")
        self.assertEqual(self.st(pad), "manual")
        with self.assertRaises(c.Refuse):
            pad.apply()

    def test_install_and_undo(self):
        t = self.tool()
        self.replies.update({"dkms status": "hid-xpadneo/v0.10.5, 6.12, x86_64: installed\n",
                             "timeout 15 bluetoothctl devices": "Device %s Pad\n" % self.MAC,
                             "timeout 15 bluetoothctl info": "Modalias: " + t.MODALIAS})
        t.install()
        self.assertIn(self.MAC.lower() + "+7", c.rd("/etc/modprobe.d/xpadneo-local.conf"))
        self.assertEqual(c.rd("/etc/gamepad-fix.conf"), "MAC=%s\n" % self.MAC)
        self.assertFalse([x for x in self.calls if x.startswith("git")])
        t.undo()
        self.assertFalse(os.path.exists(c.P("/etc/gamepad-fix.conf")))

    def test_refusals(self):
        t = self.tool()
        for mac in (None, "nonsense", self.MAC + "\n"):
            with self.assertRaises(c.Refuse):
                t.install(mac)
        self.w("/etc/modprobe.d/xbox_bt.conf", "mine")
        with self.assertRaises(c.Refuse):
            t.install(self.MAC)
        self.assertEqual(c.rd("/etc/modprobe.d/xbox_bt.conf"), "mine")

    def test_moved_tag_is_not_built(self):
        t = self.tool()
        self.w("/lib/modules/%s/build/x" % os.uname().release)
        self.replies.update({"sh -c": "/usr/bin/x\n", "git -C": "deadbeef\n"})
        with self.assertRaises(c.Refuse):
            t.install(self.MAC)
        self.assertFalse(os.path.exists(c.P("/etc/gamepad-fix.conf")))


class Waydroid(Base):
    CFG = "[waydroid]\narch = x86_64\n\n[properties]\nkeep.Me = 1\n"

    def tool(self):
        import importlib.machinery
        path = os.path.join(TOP, "fixes/waydroid-x11/waydroid-setup")
        l = importlib.machinery.SourceFileLoader("waydroid_setup", path)
        m = importlib.util.module_from_spec(importlib.util.spec_from_loader("waydroid_setup", l))
        l.exec_module(m)
        self.addCleanup(sys.modules.__setitem__, "common", c)
        m.c = c
        self.w("/etc/os-release", "VERSION_CODENAME=trixie\n")
        self.w("/proc/cpuinfo", "flags : sse4_2 ssse3\n")
        return m

    def zip(self, *names):
        import io, zipfile
        b = io.BytesIO()
        with zipfile.ZipFile(b, "w") as z:
            for n in names:
                z.writestr(n, "data")
        return b.getvalue()

    def test_never_automatic(self):
        self.assertEqual(self.st(way), "not-needed")
        self.w("/proc/cpuinfo", "flags : sse4_2\n")
        self.assertEqual(self.st(way), "manual")
        for f in (way.apply, way.undo):
            with self.assertRaises(c.Refuse):
                f()
        self.w("/usr/bin/waydroid")
        self.assertEqual(self.st(way), "not-needed")

    def test_install_and_undo(self):
        t = self.tool()
        self.replies["ufw status"] = "Status: active\n"
        t.install("someone")
        self.assertTrue(os.access(c.P("/usr/local/bin/android-x11"), os.X_OK))
        self.assertIn("someone", c.rd("/etc/tmpfiles.d/waydroid-gamepad.conf"))
        self.assertTrue(any("--no-remove" in x and "waydroid/trixie-backports" in x for x in self.calls))
        self.assertTrue(any(x.startswith("systemctl disable --now lxc-net") for x in self.calls))
        t.undo()
        self.assertIn("ufw route delete allow in on waydroid0", self.calls)
        self.assertFalse(os.path.exists(c.P("/usr/local/bin/android-x11")))
        self.assertIsNone(c.recorded("waydroid-x11"))

    def test_existing_lxc_and_no_ufw_left_alone(self):
        t = self.tool()
        self.replies["dpkg-query"] = "install ok installed"
        t.install("someone")
        self.assertFalse([x for x in self.calls if "lxc-net" in x or x.startswith("ufw allow")])

    def test_install_refusals(self):
        t = self.tool()
        self.w("/usr/local/bin/android-x11", "mine")
        with self.assertRaises(c.Refuse):
            t.install("someone")
        self.assertEqual(c.rd("/usr/local/bin/android-x11"), "mine")
        c.rm("/usr/local/bin/android-x11")
        self.w("/etc/os-release", "VERSION_CODENAME=bookworm\n")
        with self.assertRaises(c.Refuse):
            t.install("someone")

    def test_arm_cycle(self):
        t = self.tool()
        self.w(t.CFG, self.CFG)
        data = self.zip("r/prebuilts/lib64/libhoudini.so", "r/prebuilts/bin/houdini", "r/prebuilts/etc/init/x.rc",
                        "r/prebuilts/etc/binfmt_misc/arm_exe", "r/prebuilts/etc/cpuinfo.arm64.txt", "r/README.md")
        t.fetch = lambda url, sha: data
        t.arm("houdini")
        o = c.P(t.OVERLAY)
        self.assertTrue(os.access(o + "/bin/houdini", os.X_OK))
        self.assertEqual(sorted(os.listdir(o)), ["bin", "etc", "lib64"])
        self.assertEqual(os.listdir(o + "/etc"), ["cpuinfo.arm64.txt"])
        self.assertIn("libhoudini.so", c.rd(t.CFG))
        t.arm("ndk")
        self.assertIn("libndk_translation.so", c.rd(t.CFG))
        t.arm("none")
        self.assertFalse(os.path.exists(o))
        self.assertNotIn("native.bridge", c.rd(t.CFG))
        self.assertIn("keep.Me = 1", c.rd(t.CFG))

    def test_arm_refusals(self):
        t = self.tool()
        with self.assertRaises(c.Refuse):
            t.arm("houdini")
        self.w(t.CFG, self.CFG)
        with self.assertRaises(c.Refuse):
            t.unpack(self.zip("r/prebuilts/lib/../../../x"), self.r + "/out")
        self.w(t.OVERLAY + "/lib/mine.so")
        with self.assertRaises(c.Refuse):
            t.arm("houdini")
        self.replies["pgrep"] = "42\n"
        for f in (lambda: t.arm("none"), lambda: t.strict("off")):
            with self.assertRaises(c.Refuse):
                f()

    def test_foreign_arm_setup_is_kept(self):
        t = self.tool()
        self.w(t.CFG, self.CFG + "ro.dalvik.vm.native.bridge = other.so\n")
        t.fetch = lambda url, sha: self.zip("r/prebuilts/lib/a.so")
        with self.assertRaises(c.Refuse):
            t.arm("houdini")
        self.assertIn("other.so", c.rd(t.CFG))

    def test_wrong_hash(self):
        import io
        t = self.tool()
        t.urllib.request.urlopen, real = (lambda *a, **k: io.BytesIO(b"evil")), t.urllib.request.urlopen
        self.addCleanup(setattr, t.urllib.request, "urlopen", real)
        with self.assertRaises(c.Refuse):
            t.fetch(*t.LAYERS["ndk"][:2])

    def test_strict_cycle(self):
        t = self.tool()
        with self.assertRaises(c.Refuse):
            t.strict("off")
        for f in t.NNP_FILES:
            self.w(f, "a = 1\nlxc.no_new_privs = 0\n")
        t.strict("on")
        self.assertIn("privs = 0", c.rd(t.NNP_FILES[0]))        # not ours, left alone
        t.strict("off")
        self.assertIn(t.KEEP, c.rd(t.DROPIN))
        t.undo()
        self.assertFalse(os.path.exists(c.P(t.KEEP)))
        self.assertIn("a = 1\nlxc.no_new_privs = 1\n", c.rd(t.NNP_FILES[1]))

    def test_forged_record(self):
        t = self.tool()
        c.record("waydroid-x11", {"files": ["/etc/passwd"]})
        with self.assertRaises(c.Refuse):
            t.undo()


class Remote(Base):
    NETMAP = """{
\t"Peers": [
\t\t{
\t\t\t"Endpoints": [
\t\t\t\t"203.0.113.9:41641",
\t\t\t\t"[2001:db8::1]:41641",
\t\t\t\t"10.9.0.2:41641"
\t\t\t],
\t\t\t"Name": "other-mac.example.ts.net."
\t\t},
\t\t{
\t\t\t"Endpoints": [
\t\t\t\t"203.0.113.7:41641",
\t\t\t\t"[2001:db8::7]:41641",
\t\t\t\t"192.168.97.0:41641",
\t\t\t\t"10.9.0.7:41641"
\t\t\t],
\t\t\t"Name": "test-mac.example.ts.net."
\t\t}
\t]
}
"""

    def test_never_automatic(self):
        for m in (desk, vnc):
            self.assertEqual(self.st(m), "manual")
            for f in (m.apply, m.undo):
                with self.assertRaises(c.Refuse):
                    f()

    def sh(self, script, env=None):
        import subprocess
        bin_ = os.path.join(self.r, "bin")
        os.makedirs(bin_, exist_ok=True)
        for name, body in (("tailscale", "cat '%s/netmap'" % self.r),
                           ("ip", "echo '2: wlan0    inet 10.9.0.5/24 brd 10.9.0.255'; "
                                  "echo '3: tailscale0    inet 100.64.0.5/32'")):
            with open(os.path.join(bin_, name), "w") as f:
                f.write("#!/bin/sh\n%s\n" % body)
            os.chmod(os.path.join(bin_, name), 0o755)
        with open(os.path.join(self.r, "netmap"), "w") as f:
            f.write(self.NETMAP)
        e = dict(os.environ, PATH=bin_ + ":" + os.environ["PATH"], HOME=self.r, **(env or {}))
        return subprocess.run(["bash", "-c", script], env=e, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT)

    def lookup(self, host):
        tool = os.path.join(TOP, "fixes/deskflow-link/deskflow-link")
        return self.sh("HOST=%s; source <(sed -n '/^ts_lan_ip()/,/^}/p' '%s'); ts_lan_ip" % (host, tool)).stdout.strip()

    def test_tailscale_lookup_picks_own_subnet(self):
        self.assertEqual(self.lookup("Test-Mac.local"), "10.9.0.7")
        self.assertEqual(self.lookup("other-mac"), "10.9.0.2")
        self.assertEqual(self.lookup("missing.local"), "")

    def test_linked_to_reads_established_connections(self):
        tool = os.path.join(TOP, "fixes/deskflow-link/deskflow-link")
        with open(os.path.join(self.r, "tcp"), "w") as f:
            f.write("  sl  local_address rem_address   st\n"
                    "   0: 0501A8C0:A1B2 8001A8C0:60F0 01 0\n"     # 192.168.1.128:24816, established
                    "   1: 0501A8C0:A1B3 0702A8C0:60F0 06 0\n")    # 192.168.2.7, TIME_WAIT
        with open(os.path.join(self.r, "df.conf"), "w") as f:
            f.write("[core]\nport=24816\n")
        def linked(ip):
            return self.sh("CONF='%s/df.conf'; DESKFLOW_PROC_TCP='%s/tcp'; source <(sed -n '/^linked_to()/,/^}/p' '%s'); "
                           "linked_to %s" % (self.r, self.r, tool, ip)).returncode == 0
        self.assertTrue(linked("192.168.1.128"))
        self.assertFalse(linked("192.168.2.7"))
        self.assertFalse(linked("192.168.1.12"))
        self.assertFalse(linked("my-mac.local"))

    def test_b20e_link_help(self):
        tool = os.path.join(TOP, "fixes/deskflow-link/b20e-link")
        r = self.sh("B20E= sh '%s' help" % tool)
        self.assertEqual(r.returncode, 0)
        self.assertIn("b20e-link start", r.stdout)
        self.assertIn("~/.config/b20e-link", r.stdout)
        self.assertNotIn("PORT=", r.stdout)
        for cmd in ("bogus", "off", "on", "unlink"):           # one name per command, no aliases
            r = self.sh("B20E=x sh '%s' %s" % (tool, cmd))
            self.assertNotEqual(r.returncode, 0, cmd)
            self.assertIn("Unknown command: " + cmd, r.stdout)

    def test_needs_a_host_and_rejects_bad_ones(self):
        tool = os.path.join(TOP, "fixes/deskflow-link/deskflow-link")
        for args in ("start", "connect", "connect 'x;rm'", "start 'a b'"):
            r = self.sh("%s %s" % (tool, args))
            self.assertNotEqual(r.returncode, 0, args)
        self.assertIn("give the server's name", self.sh(tool + " start").stdout)


class WifiFixScript(unittest.TestCase):
    """wifi-fix's settings and commands, with stand-ins (no root, no hardware)."""
    tool = os.path.join(TOP, "fixes/wifi-bar-unassigned/wifi-fix")

    def run_(self, args, conf=None):
        import subprocess
        d = tempfile.mkdtemp()
        if conf is not None:
            with open(os.path.join(d, "wifi-fix.conf"), "w") as f:
                f.write(conf)
        env = dict(os.environ, WIFI_FIX_CONF=os.path.join(d, "wifi-fix.conf"), WIFI_FIX_RUN=d, WIFI_FIX_LIB=d,
                   WIFI_FIX_PCI=d)
        return subprocess.run(["sh", self.tool] + args, env=env, capture_output=True, text=True,
                              stdin=subprocess.DEVNULL)

    def test_config_shows_defaults_and_falls_back(self):
        r = self.run_(["config"], conf="check=on\nauto-reboot = off  # mine\nmax-reboots=99\n")
        self.assertIn("auto-reboot=off", r.stdout)
        self.assertIn('max-reboots=2   ("99" is not valid, using the default)', r.stdout)
        r = self.run_(["config"], conf="")
        self.assertIn("check=on   (not set, the default)", r.stdout)

    def test_one_name_per_command(self):
        self.assertIn("wifi-fix status", self.run_(["help"]).stdout)
        for cmd in ("--status", "--force", "--boot", "force", "bogus"):
            r = self.run_([cmd])
            self.assertEqual(r.returncode, 2, cmd)
            self.assertIn("Unknown command", r.stderr)


class TypeKeys(unittest.TestCase):
    """deskflow-type: terminal bytes to xdotool key names."""

    @classmethod
    def setUpClass(cls):
        from importlib.machinery import SourceFileLoader
        path = os.path.join(TOP, "fixes/deskflow-link/deskflow-type")
        loader = SourceFileLoader("dtype", path)
        spec = importlib.util.spec_from_loader("dtype", loader)
        cls.m = importlib.util.module_from_spec(spec)
        loader.exec_module(cls.m)

    def keys(self, data, final=True):
        return self.m.parse(data, final)

    def test_text_and_controls(self):
        k, rest, q = self.keys(b"Hi 1!\r\t\x7f\x03")
        self.assertEqual(k, ["H", "i", "U0020", "1", "U0021", "Return", "Tab", "BackSpace", "ctrl+c"])
        self.assertEqual((rest, q), (b"", False))

    def test_utf8_even_when_split(self):
        k, rest, _ = self.keys("é".encode()[:1], final=False)
        self.assertEqual((k, rest), ([], "é".encode()[:1]))
        self.assertEqual(self.keys("é€".encode())[0], ["U00E9", "U20AC"])

    def test_arrows_function_keys_and_modifiers(self):
        data = b"\x1b[A\x1bOP\x1b[15~\x1b[1;5C\x1b[3~\x1b[1;2D\x1b[Z\x1b[5;3~"
        self.assertEqual(self.keys(data)[0],
                         ["Up", "F1", "F5", "ctrl+Right", "Delete", "shift+Left", "shift+Tab", "alt+Prior"])

    def test_escape_alone_alt_and_waiting(self):
        self.assertEqual(self.keys(b"\x1b", final=False), ([], b"\x1b", False))
        self.assertEqual(self.keys(b"\x1b[1;5", final=False)[1], b"\x1b[1;5")
        self.assertEqual(self.keys(b"\x1b")[0], ["Escape"])
        self.assertEqual(self.keys(b"\x1bx\x1b\x1b[B\x1b\x1b")[0], ["alt+x", "alt+Down", "alt+Escape"])

    def test_quit_and_ignored_sequences(self):
        self.assertEqual(self.keys(b"a\x1dbc"), (["a"], b"", True))
        self.assertEqual(self.keys(b"\x1b[200~x\x1b[201~\x1b[?1;2c")[0], ["x"])

    def test_runs_in_a_terminal(self):
        import pty, select, subprocess, time
        tool = os.path.join(TOP, "fixes/deskflow-link/deskflow-type")
        pid, fd = pty.fork()
        if pid == 0:
            os.environ["DESKFLOW_TYPE_DRY"] = "1"
            os.execv(sys.executable, [sys.executable, tool])
        out = b""
        def read_until(text):
            nonlocal out
            end = time.time() + 5
            while text not in out and time.time() < end:
                if select.select([fd], [], [], 0.2)[0]:
                    try:
                        out += os.read(fd, 1024)
                    except OSError:
                        break
        read_until(b"ends.")
        os.write(fd, b"a\x1b")
        time.sleep(0.2)                       # a lone Escape is pressed after a short wait
        os.write(fd, b"\x1b[A\x1d")
        read_until(b"Stopped.")
        os.waitpid(pid, 0)
        os.close(fd)
        text = out.decode()
        self.assertLess(text.index("key a"), text.index("key Escape"))
        self.assertLess(text.index("key Escape"), text.index("key Up"))
        self.assertIn("Stopped.", text)
        r = subprocess.run([sys.executable, tool], stdin=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        self.assertIn("needs a terminal", r.stderr)



class PegasusGames(Base):
    HOME = "/home/u"
    ROM = "/mnt/sd/ROM"

    def tool(self):
        import importlib.machinery, io, json, zipfile
        path = os.path.join(TOP, "fixes/pegasus-games/pegasus-setup")
        l = importlib.machinery.SourceFileLoader("pegasus_setup", path)
        m = importlib.util.module_from_spec(importlib.util.spec_from_loader("pegasus_setup", l))
        l.exec_module(m)
        self.addCleanup(sys.modules.__setitem__, "common", c)
        m.c = c
        m.need_tools = lambda: None
        old = os.environ.get("HOME")
        os.environ["HOME"] = self.HOME
        self.addCleanup(os.environ.__setitem__, "HOME", old)

        def zipped(name):
            b = io.BytesIO()
            with zipfile.ZipFile(b, "w") as z:
                z.writestr(name, "binary")
            return b.getvalue()

        def fetch(url, sha=None):
            self.calls.append("fetch " + url)
            if url == m.PEGASUS_API:
                return json.dumps({"assets": [{"name": "x_android.apk", "browser_download_url": "apk"},
                                              {"name": "p_x11-static.zip", "browser_download_url": "pz"}]})
            if url == "pz":
                return zipped("pegasus-fe")
            return zipped(url.rsplit("/", 1)[1][:-4])
        m.fetch = fetch
        os.makedirs(c.P(self.ROM))
        self.w(self.HOME + "/.local/opt/skyscraper/bin/Skyscraper")     # skip the real build
        self.w(self.HOME + "/.skyscraper/config.ini", "[main]\n; keep me\n")
        self.w(self.HOME + "/.config/pegasus-frontend/game_dirs.txt", "/old\n")
        self.w(self.HOME + "/.config/pegasus-frontend/settings.txt", "providers.steam.enabled: true\n")
        return m

    def test_never_automatic(self):
        self.assertEqual(self.st(peg), "manual")
        for f in (peg.apply, peg.undo):
            with self.assertRaises(c.Refuse):
                f()

    def test_install_twice_and_undo(self):
        t = self.tool()
        t.install(self.ROM)
        t.install(self.ROM)
        H, cfg = self.HOME, c.rd(self.HOME + "/.skyscraper/config.ini")
        self.assertEqual(cfg.count(t.BEGIN), 1)
        self.assertIn('frontend="pegasus"', cfg)
        self.assertIn('inputFolder="/mnt/sd/ROM/Sony PlayStation"', cfg)
        self.assertIn(";userCreds=", cfg)
        self.assertEqual(os.stat(c.P(H + "/.skyscraper/config.ini")).st_mode & 0o777, 0o600)
        self.assertTrue(os.access(c.P(H + "/.local/opt/pegasus/pegasus-fe"), os.X_OK))
        self.assertTrue(os.path.exists(c.P(H + "/.var/app/org.libretro.RetroArch/config/retroarch/cores/mgba_libretro.so")))
        self.assertIn("ROM=/mnt/sd/ROM\n", c.rd(H + "/.local/bin/pegasus-launch"))
        self.assertIn("/mnt/sd/ROM/Nintendo DS\n", c.rd(H + "/.config/pegasus-frontend/game_dirs.txt"))
        self.assertIn("providers.steam.enabled: false", c.rd(H + "/.config/pegasus-frontend/settings.txt"))
        self.assertTrue(any(x.startswith("flatpak override --user --filesystem=/mnt/sd/ROM") for x in self.calls))
        t.undo()
        cfg = c.rd(H + "/.skyscraper/config.ini")
        self.assertNotIn(t.BEGIN, cfg)
        self.assertIn("; keep me", cfg)
        self.assertEqual(c.rd(H + "/.config/pegasus-frontend/game_dirs.txt"), "/old\n")
        self.assertIn("providers.steam.enabled: true", c.rd(H + "/.config/pegasus-frontend/settings.txt"))
        self.assertFalse(os.path.exists(c.P(H + "/.local/bin/pegasus-launch")))
        self.assertFalse(os.path.exists(c.P(H + "/.local/opt/pegasus")))
        self.assertTrue(os.path.exists(c.P(H + "/.local/opt/skyscraper/bin/Skyscraper")))   # was there before
        with self.assertRaises(c.Refuse):
            t.undo()

    def test_refusals(self):
        t = self.tool()
        with self.assertRaises(c.Refuse):
            t.install("/no/such/ROM")
        self.w(self.HOME + "/.skyscraper/config.ini", "[main]\n[nds]\ninputFolder=x\n")
        with self.assertRaises(c.Refuse):
            t.install(self.ROM)

    def test_systems_match_launcher(self):
        import re
        t = self.tool()
        with open(os.path.join(TOP, "fixes/pegasus-games/pegasus-launch")) as f:
            text = f.read()
        sys_map = dict(re.findall(r'\[(\w+)\]="([^"]+)"', re.search(r"declare -A SYS=\((.*)\)", text).group(1)))
        self.assertEqual(sys_map, {p: f for p, f, _ in t.SYSTEMS})
        self.assertIn("ROM=%s\n" % t.ROM, text)


class SteamList(unittest.TestCase):
    def test_skips_tools_finds_art_and_store_details(self):
        import json, subprocess
        h = tempfile.mkdtemp()
        steam, lib, store = h + "/.local/share/Steam", h + "/sd/Lib", h + "/store"
        for d in (steam + "/steamapps", lib + "/steamapps", store):
            os.makedirs(d)
        with open(steam + "/steamapps/libraryfolders.vdf", "w") as f:
            f.write('"libraryfolders"\n{\n "0" { "path" "%s" }\n "1" { "path" "/gone" }\n "2" { "path" "%s" }\n}\n' % (steam, lib))
        for d, appid, name in ((steam, 4183110, "Steam Linux Runtime 4.0"), (steam, 1493710, "Proton Experimental"),
                               (lib, 228980, "Steamworks Common Redistributables"), (lib, 291550, "Brawlhalla"),
                               (lib, 383980, "Offline Game")):
            with open("%s/steamapps/appmanifest_%d.acf" % (d, appid), "w") as f:
                f.write('"AppState"\n{\n\t"appid"\t\t"%d"\n\t"name"\t\t"%s"\n}\n' % (appid, name))
        art = steam + "/appcache/librarycache/291550"
        os.makedirs(art + "/abc")
        for n in ("library_600x900.jpg", "logo.png", "abc/library_header.jpg"):
            open(os.path.join(art, n), "w").close()
        open(store + "/shot.jpg", "w").close()
        shots = [{"path_full": "file://%s/shot.jpg" % store}] * 6
        with open(store + "/app-291550", "w") as f:
            json.dump({"291550": {"success": True, "data": {
                "short_description": "Fight &amp; win.", "about_the_game": "<p>First</p><br>Second <b>part</b>",
                "release_date": {"date": "Oct 17, 2017"}, "developers": ["Dev"], "publishers": ["Pub"],
                "genres": [{"description": "Action"}, {"description": "Indie"}], "screenshots": shots}}}, f)
        # app-383980 is missing: that game stays without details and is tried again next time
        env = {"HOME": h, "PATH": os.environ["PATH"], "PEGASUS_STEAM_STORE": "file://%s/app-" % store}
        launcher = os.path.join(TOP, "fixes/pegasus-games/pegasus-launch")
        for _ in range(2):
            subprocess.run(["bash", "-c", 'source "$1"; steam_list', "x", launcher], check=True, env=env,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        out = open(h + "/.config/pegasus-frontend/steam/metadata.pegasus.txt").read()
        self.assertEqual(out.count("game: "), 2)
        self.assertNotIn("Runtime", out)
        self.assertIn("launch: %s/.local/bin/pegasus-launch steam-game 291550" % h, out)
        self.assertIn("summary: Fight & win.\n", out)
        self.assertIn("description: First\n  .\n  Second part\n", out)
        self.assertIn("release: 2017-10-17\ndeveloper: Dev\npublisher: Pub\ngenre: Action, Indie\n", out)
        self.assertIn("assets.boxFront: %s/library_600x900.jpg" % art, out)
        self.assertIn("assets.banner: %s/abc/library_header.jpg" % art, out)
        saved = h + "/.local/share/pegasus-launch/steam"
        self.assertIn("assets.screenshot: %s/291550/screenshot-1.jpg\n" % saved, out)
        self.assertIn("  %s/291550/screenshot-4.jpg\n" % saved, out)
        self.assertNotIn("screenshot-5", out)
        self.assertFalse(os.path.exists(saved + "/383980/details.json"))


class SteamGame(unittest.TestCase):
    """pegasus-launch steam-game: return when the game ends, or at once when Pegasus is gone."""
    LAUNCHER = os.path.join(TOP, "fixes/pegasus-games/pegasus-launch")
    RUN = 'source "$1"; steam() { :; }; setsid() { :; }; steam_game "$2"'

    def fake_game(self, seconds):
        import subprocess, random
        appid = str(random.randint(800000, 899999))
        tag = "reaper Steam" + "Launch AppId=%s -- fake" % appid     # never whole in any command line here
        g = subprocess.Popen(["bash", "-c", 'exec -a "$1" sleep "$2"', "x", tag, str(seconds)])
        self.addCleanup(g.kill)
        return appid, g

    def test_returns_after_game_ends(self):
        import subprocess, time
        appid, _ = self.fake_game(2)
        time.sleep(0.3)
        t0 = time.time()
        subprocess.run(["bash", "-c", self.RUN, "x", self.LAUNCHER, appid], timeout=30, check=True)
        self.assertTrue(5 < time.time() - t0 < 12)

    def test_stops_waiting_when_pegasus_is_gone(self):
        import subprocess, time
        appid, game = self.fake_game(60)
        time.sleep(0.3)
        pegasus = subprocess.Popen(["bash", "-c", 'bash -c "$1" x "$2" "$3" & wait', "x", self.RUN, self.LAUNCHER, appid])
        time.sleep(2)
        waiter = subprocess.run(["pgrep", "-P", str(pegasus.pid)], stdout=subprocess.PIPE, text=True).stdout.split()
        self.assertEqual(len(waiter), 1)
        pegasus.kill()
        pegasus.wait()
        time.sleep(3)
        self.assertFalse(os.path.exists("/proc/%s" % waiter[0]) and "Z" not in open("/proc/%s/stat" % waiter[0]).read().split()[2])
        self.assertIsNone(game.poll())          # the game keeps running


class GamepadQuickReset(unittest.TestCase):
    """gamepad-fix --disconnect against a fake bluetoothctl that replays a timeline after the disconnect."""
    FAKE = """#!/bin/sh
D=$(dirname "$0")
case "$1" in
  disconnect) date +%s > "$D/t0" ;;
  info)
    echo "Paired: yes"; echo "Bonded: yes"
    if [ ! -f "$D/t0" ]; then echo "Connected: $START"; exit; fi
    e=$(( $(date +%s) - $(cat "$D/t0") ))
    case "$MODE" in
      stable) [ $e -ge 2 ] && echo "Connected: yes" || echo "Connected: no" ;;
      broken) [ $e -ge 2 ] && [ $e -lt 4 ] && echo "Connected: yes" || echo "Connected: no" ;;
      gone) echo "Connected: no" ;;
    esac ;;
esac
"""

    def run_tool(self, mode, start="yes"):
        import subprocess
        d = tempfile.mkdtemp()
        with open(d + "/bluetoothctl", "w") as f:
            f.write(self.FAKE)
        os.chmod(d + "/bluetoothctl", 0o755)
        with open(d + "/conf", "w") as f:
            f.write("MAC=AA:BB:CC:DD:EE:FF\n")
        env = dict(os.environ, PATH=d + ":" + os.environ["PATH"], MODE=mode, START=start,
                   GAMEPAD_FIX_CONF=d + "/conf", GAMEPAD_FIX_SYS=d + "/sys")
        r = subprocess.run([sys.executable, os.path.join(TOP, "fixes/gp200-gamepad/gamepad-fix"), "--disconnect"],
                           env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, text=True, timeout=90)
        return r.returncode, r.stdout

    def test_reconnects_and_stays(self):
        code, out = self.run_tool("stable")
        self.assertEqual(code, 0)
        self.assertIn("Disconnected.", out)
        self.assertIn("it stays connected", out)
        self.assertNotIn("Re-pairing", out)

    def test_broken_pairing_goes_to_repair(self):
        code, out = self.run_tool("broken")
        self.assertIn("the pairing broke", out)
        self.assertIn("Re-pairing", out)          # then stops: no keyboard in the test
        self.assertEqual(code, 1)

    def test_already_disconnected_only_waits(self):
        code, out = self.run_tool("gone", start="no")
        self.assertNotIn("Force-disconnecting", out)
        self.assertIn("did not come back", out)
        self.assertEqual(code, 1)


class MacStream(unittest.TestCase):
    """mac-stream (this PC) and b20e-stream (the Mac), with stand-ins for the Mac's tools."""
    PC = os.path.join(TOP, "fixes/mac-stream/mac-stream")
    MAC = os.path.join(TOP, "fixes/mac-stream/b20e-stream")

    def setUp(self):
        self.d = tempfile.mkdtemp()

    def sh(self, script, env=None, timeout=60):
        e = dict(os.environ, HOME=self.d, **(env or {}))
        return subprocess.run(["bash", "-c", script], env=e, text=True, timeout=timeout,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT)

    def stub(self, name, body):
        os.makedirs(self.d + "/bin", exist_ok=True)
        with open(self.d + "/bin/" + name, "w") as f:
            f.write("#!/bin/sh\n" + body)
        os.chmod(self.d + "/bin/" + name, 0o755)

    def test_fix_is_manual(self):
        self.assertEqual(mac.check()[0], "manual")
        self.assertRaises(c.Refuse, mac.apply)

    def test_help_and_unknown_commands(self):
        r = self.sh("'%s' help" % self.PC)
        self.assertEqual(r.returncode, 0)
        self.assertIn("mac-stream start HOST", r.stdout)
        r = self.sh("B20E= sh '%s' help" % self.MAC)                 # help works before any setup
        self.assertEqual(r.returncode, 0)
        self.assertIn("b20e-stream stop", r.stdout)
        self.assertNotIn("PORT=", r.stdout)
        for tool, env in ((self.PC, ""), (self.MAC, "B20E=x sh ")):
            r = self.sh("%s'%s' bogus" % (env, tool))
            self.assertEqual(r.returncode, 2)
            self.assertIn("Unknown command: bogus", r.stdout)

    def test_mac_script_is_posix_sh(self):
        for shell in ("sh", "bash --posix"):
            self.assertEqual(self.sh("%s -n '%s'" % (shell, self.MAC)).returncode, 0, shell)

    def test_paired_matches_sunshine_unique_id(self):
        conf = self.d + "/Moonlight.conf"
        with open(conf, "w") as f:
            f.write('[General]\nfps=60\n\n[hosts]\n1\\uuid=ABCD-1234\n1\\localaddress=10.0.0.5\n'
                    '1\\srvcert="@ByteArray(-----BEGIN CERTIFICATE-----\\nMIIC)"\n2\\uuid=NO-CERT\nsize=2\n')
        def paired(server):
            return self.sh("source <(sed -n '/^paired()/,/^}/p' '%s'); CONF='%s'; server_id() { echo %s; }; paired x"
                           % (self.PC, conf, server)).returncode == 0
        self.assertTrue(paired("ABCD-1234"))
        self.assertFalse(paired("NO-CERT"))       # known but never paired
        self.assertFalse(paired("OTHER"))
        self.assertFalse(paired("''"))            # Sunshine not answering

    def test_stream_follows_the_tv_mode(self):
        self.stub("xrandr", "cat <<'X'\nScreen 0: minimum 8 x 8, current 1280 x 720\n"
                  "HDMI-2 connected 1280x720+0+0 (normal) 708mm x 398mm\n"
                  "   1280x720      60.00*   50.00    59.94\n   1920x1080     60.00 +  50.00\n"
                  "DP-1 disconnected (normal)\nX\n")
        r = self.sh("XDISPLAY=:0; XAUTH=x; source <(sed -n '/^tv_mode()/,/^}/p' '%s'); tv_mode" % self.PC,
                    env={"PATH": self.d + "/bin:" + os.environ["PATH"]})
        self.assertEqual(r.stdout.strip(), "1280x720 60")

    def mac_fakes(self, awdl_rule=True):
        """A Mac whose B20E is paired, with Sunshine, sound and AWDL stand-ins."""
        d = self.d
        os.makedirs(d + "/.config", exist_ok=True)
        with open(d + "/.config/b20e-link", "w") as f:
            f.write("me@pc\n")
        with open(d + "/audio", "w") as f:
            f.write("MacBook Speakers\n")
        with open(d + "/awdl", "w") as f:
            f.write("UP\n")
        if awdl_rule:
            open(d + "/nopasswd", "w").close()
        self.stub("route", 'echo "  interface: en0"\n')
        self.stub("ipconfig", "echo 10.0.0.5\n")
        self.stub("nc", '[ -f "$FAKE/sun.up" ]\n')
        self.stub("sunshine", 'case "$1" in --creds) exit 0 ;; esac\ntouch "$FAKE/sun.up"\n'
                  'trap \'rm -f "$FAKE/sun.up"; exit 0\' TERM\nwhile :; do sleep 1; done\n')
        self.stub("SwitchAudioSource", 'case "$1" in -c) cat "$FAKE/audio" ;; -s) echo "$2" > "$FAKE/audio" ;; '
                  '-a) printf "BlackHole 2ch\\nMacBook Speakers\\nMMAudio Device\\n" ;; esac\n')
        self.stub("ifconfig", 'case "$2" in down|up) echo "$2" | tr a-z A-Z > "$FAKE/awdl" ;; '
                  '*) grep -q UP "$FAKE/awdl" && echo "awdl0: flags=8943<UP,BROADCAST>" || echo "awdl0: flags=8902<BROADCAST>" ;; esac\n')
        self.stub("sudo", '[ "$1" = -n ] && shift && { [ -f "$FAKE/nopasswd" ] || exit 1; }\nshift; exec ifconfig "$@"\n')
        self.stub("ssh", 'while [ $# -gt 0 ]; do case "$1" in -o) shift 2 ;; -*) shift ;; *) break ;; esac; done\n'
                  'shift; set -- $*; echo "$2" >> "$FAKE/pc.log"\ncase "$2" in\n'
                  '  start) rm -f "$FAKE/ended"; echo "Streaming $3 to the TV." ;;\n'
                  '  stop) touch "$FAKE/ended" ;;\n'
                  '  wait) until [ -f "$FAKE/ended" ]; do sleep 1; done ;;\n'
                  '  mode) echo "1280x720 60" ;;\n'
                  '  *b20e-screen.m) cat "$FAKE/screen.m" ;;\n'
                  '  *b20e-stream) cat "$FAKE/b20e-stream" ;;\nesac\n')
        return {"PATH": d + "/bin:/usr/bin:/bin", "FAKE": d, "TMPDIR": d}

    def fake_screen(self):
        """An installed b20e-screen stand-in that records its size while it runs."""
        path = self.d + "/.local/share/b20e-stream/b20e-screen"
        os.makedirs(os.path.dirname(path))
        with open(path, "w") as f:
            f.write('#!/bin/sh\necho "$1x$2" > "$FAKE/screen"\ntrap \'rm -f "$FAKE/screen"; exit 0\' TERM INT\n'
                    'echo "b20e-screen: built-in display mirrors a $1x$2 virtual screen"\n'
                    'while :; do sleep 0.1; done\n')
        os.chmod(path, 0o755)

    def read(self, name):
        with open(os.path.join(self.d, name)) as f:
            return f.read().strip()

    def test_session_undoes_everything_when_the_tv_ends_it(self):
        env = self.mac_fakes()
        self.fake_screen()
        p = subprocess.Popen(["sh", self.MAC], env=dict(env, HOME=self.d), text=True,
                             stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        for _ in range(100):                              # until the stream runs
            if os.path.exists(self.d + "/pc.log") and "wait" in self.read("pc.log"):
                break
            time.sleep(0.1)
        self.assertEqual(self.read("audio"), "BlackHole 2ch")
        self.assertEqual(self.read("awdl"), "DOWN")
        self.assertEqual(self.read("screen"), "1280x720")       # the TV's mode, from mac-stream mode
        open(self.d + "/ended", "w").close()              # Moonlight quits on the TV
        out = p.communicate(timeout=30)[0]
        self.assertEqual(p.returncode, 0, out)
        self.assertEqual(self.read("audio"), "MacBook Speakers")
        self.assertEqual(self.read("awdl"), "UP")
        self.assertFalse(os.path.exists(self.d + "/sun.up"), out)   # Sunshine quit: this script started it
        self.assertFalse(os.path.exists(self.d + "/screen"), out)   # virtual screen gone
        self.assertIn("Mac screen back to normal", out)
        self.assertEqual(self.read("pc.log").split(), ["mode", "start", "wait", "stop"])

    def test_start_and_stop_leave_a_running_sunshine_alone(self):
        env = self.mac_fakes(awdl_rule=False)
        open(self.d + "/sun.up", "w").close()             # Sunshine was already running
        r = self.sh("sh '%s' start </dev/null && sh '%s' stop" % (self.MAC, self.MAC), env=env)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("AWDL left on", r.stdout)           # no password prompt without a terminal
        self.assertNotIn("Quit Sunshine", r.stdout)
        self.assertTrue(os.path.exists(self.d + "/sun.up"))
        self.assertEqual(self.read("audio"), "MacBook Speakers")
        self.assertIn("No 16:9 screen helper yet", r.stdout)      # not built: bars, but it streams

    def test_stop_repairs_a_crashed_session(self):
        env = self.mac_fakes()                            # no records: TMPDIR emptied by a restart
        with open(self.d + "/audio", "w") as f:
            f.write("BlackHole 2ch\n")
        with open(self.d + "/awdl", "w") as f:
            f.write("DOWN\n")
        self.fake_screen()
        screen = subprocess.Popen([self.d + "/.local/share/b20e-stream/b20e-screen", "1280", "720"],
                                  env=dict(env, HOME=self.d), stdout=subprocess.DEVNULL)
        other = subprocess.Popen(["sleep", "60"])         # a stale pid record now pointing elsewhere
        with open(self.d + "/b20e-stream.%d.sunshine" % os.getuid(), "w") as f:
            f.write("%d\n" % other.pid)
        try:
            for _ in range(50):
                if os.path.exists(self.d + "/screen"):
                    break
                time.sleep(0.1)
            r = self.sh("sh '%s' status </dev/null" % self.MAC, env=env)
            self.assertIn("did not end properly", r.stdout)
            r = self.sh("sh '%s' stop </dev/null" % self.MAC, env=env)
            self.assertEqual(r.returncode, 0, r.stdout)
            self.assertEqual(self.read("audio"), "MacBook Speakers")
            self.assertEqual(self.read("awdl"), "UP")
            self.assertEqual(screen.wait(timeout=10), 0)  # the leftover 16:9 screen was ended
            self.assertIsNone(other.poll())               # the unrelated process was left alone
            self.assertNotIn("Quit Sunshine", r.stdout)
            r = self.sh("sh '%s' status </dev/null" % self.MAC, env=env)
            self.assertNotIn("did not end properly", r.stdout)
        finally:
            other.kill(); other.wait()
            if screen.poll() is None:
                screen.kill()

    def test_update_builds_the_screen_helper_once(self):
        env = self.mac_fakes()
        with open(os.path.join(TOP, "fixes/mac-stream/b20e-screen.m")) as src, open(self.d + "/screen.m", "w") as f:
            f.write(src.read())
        self.stub("clang", 'while [ $# -gt 1 ]; do [ "$1" = -o ] && out=$2; shift; done\n'
                  'echo "#!/bin/sh" > "$out"; chmod +x "$out"; echo x >> "$FAKE/clang.runs"\n')
        script = self.d + "/b20e-stream"
        with open(self.MAC) as src, open(script, "w") as f:
            f.write(src.read())
        os.chmod(script, 0o755)
        r = self.sh("sh '%s' update; sh '%s' update" % (script, script), env=env)
        self.assertIn("Built the 16:9 screen helper.", r.stdout)
        self.assertIn("16:9 screen helper up to date.", r.stdout)
        self.assertEqual(self.read("clang.runs"), "x")            # compiled once, not twice
        self.assertTrue(os.access(self.d + "/.local/share/b20e-stream/b20e-screen", os.X_OK))


class VncScreenSize(unittest.TestCase):
    """vnc-screen-size with stand-ins for xrandr and xfconf-query."""
    TOOL = os.path.join(TOP, "fixes/vnc-tailscale/vnc-screen-size")

    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.conf = self.d + "/.config/vnc-screen-size.conf"
        self.stub("xfconf-query", "echo '/Default/HDMI-2/Resolution   1360x768'\n")

    def stub(self, name, body):
        os.makedirs(self.d + "/bin", exist_ok=True)
        with open(self.d + "/bin/" + name, "w") as f:
            f.write("#!/bin/sh\n" + body)
        os.chmod(self.d + "/bin/" + name, 0o755)

    def go(self, conf=None, tv="disconnected"):
        """Run it; returns (exit code, output, size that was set or None)."""
        if conf is not None:
            os.makedirs(self.d + "/.config", exist_ok=True)
            with open(self.conf, "w") as f:
                f.write(conf)
        log = self.d + "/fb"
        if os.path.exists(log):
            os.remove(log)
        self.stub("xrandr", "[ \"$1\" = --fb ] && echo \"$2\" > '%s'\necho 'HDMI-2 %s'\n" % (log, tv))
        r = subprocess.run([self.TOOL], env=dict(os.environ, HOME=self.d, PATH=self.d + "/bin:" + os.environ["PATH"]),
                           text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        size = open(log).read().strip() if os.path.exists(log) else None
        return r.returncode, r.stdout, size

    def test_default_follows_the_tv_and_writes_the_config(self):
        self.assertEqual(self.go()[::2], (0, "1360x768"))
        self.assertIn("\nsize=tv\n", open(self.conf).read())
        self.assertEqual(self.go()[2], "1360x768")             # reading the written file gives the same

    def test_no_saved_resolution(self):
        self.stub("xfconf-query", "exit 1\n")
        self.assertEqual(self.go()[2], "1280x720")

    def test_chosen_size_and_existing_config_is_kept(self):
        for conf in ("size=1600x900\n", " size = 1600X900  # mine\n", "#size=off\nsize=tv\nsize=1600x900"):
            self.assertEqual(self.go(conf)[::2], (0, "1600x900"), conf)
            self.assertEqual(open(self.conf).read(), conf)

    def test_off_changes_nothing(self):
        self.assertEqual(self.go("size=off\n")[::2], (0, None))

    def test_bad_values_count_as_tv(self):
        for v in ("big", "1x1", "9999x9999", "1600x", "1600x900x2", "$(reboot)", "-1x900"):
            code, out, size = self.go("size=%s\n" % v)
            self.assertEqual((code, size), (0, "1360x768"), v)
            self.assertIn("not valid", out)
        self.assertEqual(self.go("")[2], "1360x768")

    def test_connected_screen_is_left_alone(self):
        self.assertEqual(self.go("size=1600x900\n", tv="connected 1280x720+0+0")[::2], (0, None))

    def test_x_not_ready_fails_so_systemd_retries(self):
        self.go()
        self.stub("xrandr", "exit 1\n")
        r = subprocess.run([self.TOOL], env=dict(os.environ, HOME=self.d, PATH=self.d + "/bin:" + os.environ["PATH"]))
        self.assertEqual(r.returncode, 1)

    def test_service_runs_it(self):
        unit = open(os.path.join(TOP, "fixes/vnc-tailscale/x11vnc.service")).read()
        self.assertIn("ExecStartPre=%h/.local/bin/vnc-screen-size\n", unit)


if __name__ == "__main__":
    unittest.main()
