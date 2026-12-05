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
| [wifi-bar-unassigned](fixes/wifi-bar-unassigned/README.md) | Wi-Fi missing after some boots | RTL8821CE card on a Braswell host bridge |
| wifi-power-save | Constant `rtw_8821ce` LPS errors | RTL8821CE card, NetworkManager, setting not chosen already |
| [gp200-gamepad](fixes/gp200-gamepad/README.md) | Bluetooth pad connects but does nothing | manual: you own a NYK Rogue GP200 |
| [waydroid-x11](fixes/waydroid-x11/README.md) | Want Android games on an X11 desktop | manual: your choice, has security trade-offs |
| steam-sd-mount | Steam SD card not mounted at boot | exactly one ext4 partition labelled `SteamSD` |
| [deskflow-link](fixes/deskflow-link/README.md) | Want a Mac's keyboard and mouse on this PC | manual: optional |
| [mac-stream](fixes/mac-stream/README.md) | Want a Mac's screen and sound on this PC's TV, smoothly | manual: optional, needs the Mac's side |
| [vnc-tailscale](fixes/vnc-tailscale/README.md) | Want to see this desktop from another computer | manual: optional, needs Tailscale |
| [pegasus-games](fixes/pegasus-games/README.md) | Want retro games and Steam in one launcher, with box art | manual: optional, per user |

**Reinstalling?** Follow [docs/fresh-install.md](docs/fresh-install.md). Games: [docs/steam.md](docs/steam.md).

```
./setup check                         # read-only; needed / not-needed / refused / manual
./setup report                        # read-only summary
sudo ./setup apply clock-utc          # one or more names; acts only on "needed"
sudo ./setup apply all                # every fix marked "needed"
sudo ./setup undo clock-utc           # reverts only what this tool recorded
```

The HDMI fix is `manual` on purpose: it needs reboots and someone watching the screen. The gamepad is `manual`
because it cannot be told from a real Xbox pad, and Waydroid, Deskflow, Mac streaming, VNC and the game launcher because they are optional. The check cannot see a Windows
disk that is unplugged, or a drive you attach later.

## Scope and status

Needs Python 3, systemd and initramfs-tools; the HDMI fix also needs GRUB. Fedora, Arch and sysvinit are not
supported. Only [one machine](tested/ervpes-b20e.md) has been tested; see there for exactly what was and was not.
The same settings were first made by hand on that PC. `./setup check` and `report` have run on it; **`setup apply` and
`undo`, and the HDMI tool's reboot steps, have only been tested with fakes or unit tests.**

Tests: `python3 -m unittest discover tests`. Agents: read [AGENTS.md](AGENTS.md). License: MIT.
