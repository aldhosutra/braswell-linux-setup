# braswell-linux-setup

Small, self-checking fixes that turn a fresh Linux install on Intel Braswell / Cherry Trail mini PCs into a usable
daily driver. Each fix detects **its own fault or component** rather than a PC model, says why it does or does not
apply, refuses when unsure, and can be undone.

**HDMI shows NO SIGNAL unless you boot with `nomodeset`?** See [fixes/hdmi-ghost-edp](fixes/hdmi-ghost-edp/README.md).

| Fix | Symptom | Applies only if |
|---|---|---|
| [hdmi-ghost-edp](fixes/hdmi-ghost-edp/README.md) | NO SIGNAL, no GPU acceleration, stuck resolution, no HDMI audio | Cherryview graphics **and** a conflicting firmware entry **and** a matching driver log |
| unused-broadcom-wl | Kernel warning at boot from `wl` | `wl` is installed, not in use, no Broadcom network device, another Wi-Fi driver works |
| smart-without-drives | `smartmontools` fails at boot | every disk is eMMC/SD |
| clock-utc | Hardware clock kept in local time | no Windows partition or EFI files, system clock synchronized |

```
./setup check                         # read-only; needed / not-needed / refused / manual
./setup report                        # read-only summary
sudo ./setup apply clock-utc          # one or more names; acts only on "needed"
sudo ./setup undo clock-utc           # reverts only what this tool recorded
```

The HDMI fix is `manual` on purpose: it needs reboots and someone watching the screen. The check cannot see a Windows
disk that is unplugged, or a drive you attach later.

## Scope and status

Needs Python 3, systemd and initramfs-tools; the HDMI fix also needs GRUB. Fedora, Arch and sysvinit are not
supported. Only [one machine](tested/ervpes-b20e.md) has been tested; see there for exactly what was and was not.
The same settings were first made by hand on that PC. `./setup check` and `report` have run on it; **`setup apply` and
`undo`, and the HDMI tool's reboot steps, have only been tested with fakes or unit tests.**

Tests: `python3 -m unittest discover tests`. Agents: read [AGENTS.md](AGENTS.md). License: MIT.
