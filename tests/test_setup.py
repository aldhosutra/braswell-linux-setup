import importlib.util, os, sys, tempfile, unittest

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
hdmi = load("fixes/hdmi-ghost-edp/fix.py", "fhdmi")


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


if __name__ == "__main__":
    unittest.main()
