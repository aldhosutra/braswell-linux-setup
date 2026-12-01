# hdmi-ghost-edp (`braswell-hdmi-fix`)

Fixes HDMI **NO SIGNAL** without `nomodeset` on some Intel Braswell / Cherry Trail mini PCs under Linux,
which also restores GPU acceleration, native resolutions and HDMI audio.

**Tested on one machine:** ERVPES B20E (Pentium J3710, HD Graphics 405 `8086:22b1`, BIOS `BSW_0128_0103`),
MX Linux 25.3 (Debian 13), kernel 6.12.118, GRUB, initramfs-tools.

> **Status.** On that PC the patched table has run through normal reboots at 1080p60 with acceleration and HDMI
> audio, installed with earlier one-off scripts. This tool's `patch` output is byte-identical to that table, and
> the parser, checks and GRUB text editing have unit tests. The tool's own `dump`, `test`, `confirm`, `apply` and
> `undo` and `restore` steps **have not yet been run end to end on hardware**. Keep a live USB at hand. Reports welcome.

## The fault

The firmware's Video BIOS Table (VBT) lists an eDP (laptop-style) screen on port B that does not exist, and gives it
the same DDC pin as the real HDMI port. `i915` finds no panel, falls back to "HDMI B", claims the pin, rejects the
real port, and sends the picture nowhere:

```
[ENCODER:98:DP B] failed to retrieve link info, disabling eDP
[ENCODER:110:HDMI C] DDC pin 4 already claimed by [ENCODER:98:HDMI B]
```

The fix zeroes the `device_type` of that one entry in a *copy* of the table, corrects the checksum, and loads it with
`i915.vbt_firmware=`. At most three bytes change. The BIOS is never written.

## Use

Run from this directory. Requires Python 3, systemd, GRUB and initramfs-tools, with `/boot` on plain ext4 or XFS.

```
./braswell-hdmi-fix check          # read-only, no root
sudo ./braswell-hdmi-fix dump      # then: reboot (dark screen, returns by itself in ~3 min)
sudo ./braswell-hdmi-fix check     # must now say the dump shows the fault
sudo ./braswell-hdmi-fix test      # then: reboot
sudo ./braswell-hdmi-fix confirm   # within 5 minutes of the test boot, only if you see a picture
sudo ./braswell-hdmi-fix apply     # then: reboot
sudo ./braswell-hdmi-fix undo      # back to the previous setup at any time
```

After a reinstall, with a saved copy of a table already proven on this exact BIOS, one step replaces all of the above:

```
sudo ./braswell-hdmi-fix restore FILE   # refuses any other file or BIOS; then: reboot
```

Leave the GRUB menu alone: each one-time entry is used once. If a screen stays dark for 14 minutes, hold the power
button and start again. After `apply`, GRUB also offers **Safe display (nomodeset)**.

## When it refuses

Everything else is refused: other graphics chips, laptop or tablet chassis, a connected eDP panel, unknown table
layouts (only BDB 194), tables without exactly this conflict, logs that do not show the fault, an existing VBT
override, unsupported boot setups, and `apply` without a recorded successful test of the same table.

## Good to know

- The kernel reports itself as tainted, because `vbt_firmware` is marked as an unsafe option.
- The table belongs to one BIOS version. Before a BIOS update run `undo`, remove `/var/lib/braswell-hdmi-fix`
  and start over afterwards.
- No firmware tables are included here; please do not attach yours to issues. Post `check` output instead.

Tests and license: see the [main README](../../README.md).
