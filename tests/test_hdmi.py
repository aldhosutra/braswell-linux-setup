"""Synthetic tables only: no vendor firmware data is stored in this repository."""
import importlib.machinery, importlib.util, os, struct, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
_l = importlib.machinery.SourceFileLoader("fix", os.path.join(HERE, "..", "fixes", "hdmi-ghost-edp", "braswell-hdmi-fix"))
fix = importlib.util.module_from_spec(importlib.util.spec_from_loader("fix", _l))
import sys
sys.dont_write_bytecode = True
_l.exec_module(fix)

EDP, HDMI, NONE = 0x1806, 0x60D2, 0


def child(t, port, pin):
    c = bytearray(33)
    struct.pack_into("<H", c, 2, t)
    c[16], c[19] = port, pin
    return bytes(c)


GOOD = [child(EDP, 7, 4), child(HDMI, 2, 4), child(NONE, 2, 4), child(NONE, 3, 3)]


def vbt(kids=GOOD, sig=b"$VBT CHERRYVIEW     ", ver=194, csize=33, fix_sum=True, pad=100):
    gd = bytes([2, 0, 0, 0, csize]) + b"".join(kids)
    blocks = bytes([1]) + struct.pack("<H", 5) + bytes(5) + bytes([2]) + struct.pack("<H", len(gd)) + gd
    bdb = b"BIOS_DATA_BLOCK " + struct.pack("<HHH", ver, 22, 22 + len(blocks)) + blocks
    hdr = bytearray(48)
    hdr[0:20] = sig
    struct.pack_into("<HHHBBI", hdr, 20, 100, 48, 48 + len(bdb), 0, 0, 48)
    d = hdr + bytearray(bdb)
    if fix_sum:
        d[26] = -sum(d) & 255
    return bytes(d) + bytes(pad)


LOG = ("[drm] [ENCODER:98:DP B] failed to retrieve link info, disabling eDP\n"
       "[ENCODER:110:HDMI C] DDC pin 4 already claimed by [ENCODER:98:HDMI B]\n")


class Patch(unittest.TestCase):
    def test_minimal_and_deterministic(self):
        a = vbt()
        b = fix.patch(a)
        self.assertEqual(b, fix.patch(a))
        self.assertEqual(len(a), len(b))
        self.assertLessEqual(sum(x != y for x, y in zip(a, b)), 3)
        self.assertEqual(sum(b[:struct.unpack_from("<H", b, 24)[0]]) & 255, 0)
        kids = fix.children(b)
        self.assertEqual(fix.ctype(kids[0][1]), 0)
        self.assertEqual([c for _, c in kids[1:]], GOOD[1:])

    def refused(self, d):
        with self.assertRaises(fix.Refuse):
            fix.patch(d)

    def test_second_run_refused(self):
        self.refused(fix.patch(vbt()))

    def test_refusals(self):
        self.refused(vbt(sig=b"$VBT BROXTON        "))
        self.refused(vbt(ver=195))
        self.refused(vbt(csize=38))
        self.refused(vbt(fix_sum=False))
        self.refused(vbt()[:60])
        self.refused(b"")
        self.refused(vbt([child(EDP, 7, 3), child(HDMI, 2, 4)]))             # no shared pin
        self.refused(vbt([child(EDP, 8, 4), child(HDMI, 2, 4)]))             # eDP not on B
        self.refused(vbt([child(EDP, 7, 4), child(EDP, 7, 4), child(HDMI, 2, 4)]))
        self.refused(vbt([child(EDP, 7, 4), child(HDMI, 2, 4), child(HDMI, 3, 4)]))
        self.refused(vbt([child(EDP, 7, 4)]))
        self.refused(vbt([child(EDP, 7, 0), child(HDMI, 2, 0)]))

    def test_truncations_never_crash(self):
        d = vbt(pad=0)
        for n in range(len(d)):
            self.refused(d[:n])


class Evidence(unittest.TestCase):
    def test_both_lines_needed(self):
        fix.log_evidence(LOG, 4, "C")
        for bad in (LOG.split("\n")[0], LOG.split("\n")[1], "", LOG.replace("pin 4", "pin 5"),
                    LOG.replace("HDMI C", "HDMI D")):
            with self.assertRaises(fix.Refuse):
                fix.log_evidence(bad, 4, "C")

    def test_opregion(self):
        v = vbt()
        self.assertEqual(fix.vbt_from_opregion((b"IntelGraphicsMem").ljust(0x400, b"\0") + v), v)
        for bad in (b"", b"IntelGraphicsMem", v):
            with self.assertRaises(fix.Refuse):
                fix.vbt_from_opregion(bad)


class Grub(unittest.TestCase):
    def test_edit_keeps_everything_else(self):
        t = 'A=1\nGRUB_CMDLINE_LINUX_DEFAULT="quiet nomodeset splash"\nGRUB_CMDLINE_LINUX=""\n'
        self.assertEqual(fix.default_args(t), ["quiet", "nomodeset", "splash"])
        self.assertEqual(fix.set_args(t, ["quiet"]),
                         'A=1\nGRUB_CMDLINE_LINUX_DEFAULT="quiet"\nGRUB_CMDLINE_LINUX=""\n')

    def test_unsafe_values_refused(self):
        for v in ('"$(x)"', '"a', '"a"; b', "`a`"):
            with self.assertRaises(fix.Refuse):
                fix.default_args("GRUB_CMDLINE_LINUX_DEFAULT=%s\n" % v)
        with self.assertRaises(fix.Refuse):
            fix.default_args("")

    def test_block_removal(self):
        mine = fix.BEGIN + "\nx\n" + fix.END + "\n"
        self.assertEqual(fix.strip_block("user\n" + mine + "more\n"), "user\nmore\n")

    def test_boot_args(self):
        fix.cmdline = lambda: ("BOOT_IMAGE=/x root=UUID=1 ro quiet nomodeset splash rootflags=a "
                               "log_buf_len=1M i915.vbt_firmware=z").split()
        self.assertEqual(fix.boot_args(["k=v"]), "ro root=UUID=1 rootflags=a k=v")


class Hardware(unittest.TestCase):
    def machine(self, dev="0x22b1", chassis="3", edp=None):
        fix.ROOT = r = tempfile.mkdtemp()
        def w(p, t):
            p = os.path.join(r, p)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w") as f:
                f.write(t)
        w("sys/bus/pci/devices/0000:00:02.0/class", "0x030000\n")
        w("sys/bus/pci/devices/0000:00:02.0/vendor", "0x8086\n")
        w("sys/bus/pci/devices/0000:00:02.0/device", dev + "\n")
        w("sys/class/dmi/id/chassis_type", chassis + "\n")
        if edp:
            w("sys/class/drm/card0-eDP-1/status", edp + "\n")
        return fix.hardware_problems()

    def tearDown(self):
        fix.ROOT = "/"

    def test_matrix(self):
        self.assertEqual(self.machine(), [])
        self.assertTrue(self.machine(dev="0x5a84"))
        self.assertTrue(self.machine(chassis="10"))
        self.assertTrue(self.machine(edp="connected"))
        self.assertEqual(self.machine(edp="disconnected"), [])


class Restore(unittest.TestCase):
    def go(self, data, bios=("V", "D")):
        root = tempfile.mkdtemp()
        os.makedirs(root + "/sys/class/dmi/id")
        for n, v in zip(("bios_version", "bios_date"), bios):
            with open(root + "/sys/class/dmi/id/" + n, "w") as f:
                f.write(v + "\n")
        with open(root + "/t.bin", "wb") as f:
            f.write(data)
        done, keep = [], {k: getattr(fix, k) for k in ("ROOT", "PROVEN", "need_root", "gate", "make_permanent")}
        try:
            fix.ROOT, fix.PROVEN = root, {fix.sha(b"good"): ("V", "D")}
            fix.need_root = fix.gate = lambda: None
            fix.make_permanent = done.append
            fix.cmd_restore(type("A", (), {"input": root + "/t.bin"}))
        finally:
            for k, v in keep.items():
                setattr(fix, k, v)
        return done

    def test_only_the_proven_table_on_its_bios(self):
        self.assertEqual(self.go(b"good"), [b"good"])
        for data, bios in ((b"other", ("V", "D")), (b"good", ("V2", "D")), (b"good", ("V", "D2"))):
            with self.assertRaises(fix.Refuse):
                self.go(data, bios)


if __name__ == "__main__":
    unittest.main()
