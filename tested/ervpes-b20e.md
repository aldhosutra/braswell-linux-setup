# ERVPES B20E

Pentium J3710, HD Graphics 405 (`8086:22b1`), Realtek RTL8821CE Wi-Fi/Bluetooth (`10ec:c821`), RTL8168 Ethernet
(`10ec:8168`), ALC269VC audio, eMMC, desktop chassis type, BIOS `BSW_0128_0103` (2024-10-17). DMI only says "Mini PC".
TV connected by HDMI. Tested 2026-12-01 on MX Linux 25.3 Xfce (Debian 13), systemd, kernel 6.12.118.

## Found and fixed

| Issue | Cause | Result |
|---|---|---|
| NO SIGNAL without `nomodeset`; 1024x768 only; software rendering; no HDMI audio | VBT lists an eDP screen on port B that shares DDC pin 4 with the real HDMI on port C, so `i915` drove port B | 1920x1080 at 60 Hz, accelerated, HDMI audio heard, H.264 decoding through `i965`; survived normal reboots |
| Kernel warning (`warn_thunk`, module `wl`) at every boot | Distro's Broadcom driver loading without Broadcom hardware | Warning gone after reboot, Wi-Fi unaffected |
| `smartmontools` failed at boot | eMMC has no SMART | No failed units |
| Hardware clock in local time | Install setting | UTC, still synchronized after reboot |
| Wi-Fi missing after some boots, `rtw_8821ce` error -12 | BIOS left the card's PCI addresses unset | Remove/rescan brought it back live; boot service installed, not yet seen on a real bad boot |
| `rtw_8821ce` LPS errors, about 187 per minute | Wi-Fi power saving | About 67 per minute with it off |
| NYK GP200 pad ignored | Not bonded; needed xpadneo with quirk 7 | Buttons right, rumble works and stops, Steam works |
| Steam "Disk Write Error" | exFAT SD card has no symlinks | ext4 `SteamSD`: symlink test passed |
| Proton games exit at launch | GPU has Vulkan 1.2, DXVK needs 1.3 | wined3d, see [docs/steam.md](../docs/steam.md) |

## Android (Waydroid), 2026-12-01/02

Waydroid 1.6.3 in nested Weston: OpenGL ES 3.2 on the HD 405, network, Play Store, sound, full screen and gamepad work.
Details, games and limits: [fixes/waydroid-x11](../fixes/waydroid-x11/README.md).

## Remote access, 2026-12-02

Tailscale, VNC through `tailscale serve`, and the Deskflow watcher all came back by themselves after reboots. The watcher
once took about 5 minutes to connect although Wi-Fi was up; the cause was not found (Mac asleep, or `.local` not
resolving), which led to the Tailscale lookup and the failure log. See [fixes/deskflow-link](../fixes/deskflow-link/README.md).

## How the display fault was found

1. `nomodeset` explained the missing acceleration, modes and HDMI audio together.
2. A one-time `i915` boot with debug logging saved logs although the screen was dark. It showed the TV being detected
   properly, `DDC pin 4 already claimed by [HDMI B]`, and `timed out waiting for [HDMI B] port ready`.
3. Changing resolutions could not have helped: the picture went to the wrong port. Failed page flips stalled startup
   for about five minutes.
4. Dumping the VBT showed the eDP entry. Disabling it in a copy (three bytes) and loading that with
   `i915.vbt_firmware=` gave a picture on the first try. `i915` loads from the initramfs, so the file must be in there.

## Traps

- Firmware boot entries list "Windows Boot Manager" and "Ubuntu" although neither is installed. Look at the disks.
- MX keeps time with `chronyd-restricted`, so `timedatectl` says NTP is inactive while the clock is synchronized.
- Ignored on purpose: the newer `iHD` video driver fails to load before `i965` works, which is normal for this chip.
- A kernel update while `nomodeset` was still needed was harmless; check that the boot entry has an initrd first.

## Not tested

Suspend, Ethernet, a kernel update after the fix, and this repository's
`apply`/`undo`, `gp200-setup`, `waydroid-setup`, `pegasus-setup`, `b20e-link`, HDMI `restore` and HDMI reboot steps: the fixes here were first made by hand.
