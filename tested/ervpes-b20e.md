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

Bluetooth pairing (a scan worked), suspend, Ethernet, a kernel update after the fix, and this repository's
`apply`/`undo` and HDMI reboot steps: the fixes here were first made by hand.
