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

## Mac streaming, 2026-12-05

Sunshine (Homebrew, M1 MacBook Air) to Moonlight 6.2.0 (Flatpak) on 5 GHz Wi-Fi; both ends strong (-40 and
-47 dBm, same channel), no Ethernet. Moonlight's own end-of-stream statistics:

| Setting | Frames shown of 60 | Lost on network | Late (jitter) | Latency |
|---|---|---|---|---|
| 1080p, 20 Mbps, H.264 | 53.3 | 1.5% | 4.9% | 16 ± 18 ms |
| 1080p, 15 Mbps | 53.5 | 1.4% | 4.6% | 9 ± 10 ms |
| 1080p, 15 Mbps, AWDL paused | 58.5 | 1.2% | 1.2% | 3 ± 1 ms |
| 720p (the TV's mode), 10 Mbps, AWDL paused | 59.0 | 1.4% | 0.1% | 4 ± 0 ms |
| the same with HEVC | 58.2 (first minute) | no decode errors, no keyframe requests after startup | | 5 ± 0 ms |

The "lost on network" share with H.264 was mostly not the network: the Mac's encoder broke the stream's
reference-frame limit every 246 frames and the decoder dropped frames until a keyframe. Hardware decoding needed the
`i965` override (1.3 to 2.3 ms a frame). Pairing through Sunshine's API worked on the Mac; the session mode
(`b20e-stream` alone), its Control-C and window-close handling, and the AWDL root helper have only been tested with
stand-ins. Sound was not working yet at the time of writing (BlackHole not loaded on the Mac).
The 16:9 screen (`b20e-screen`) was built and run by hand on the Mac (macOS on an M1 MacBook Air): the TV was filled
edge to edge and the built-in display came back on Control-C. Starting it from `b20e-stream` and building it from
`update` have only been tested with stand-ins. Details:
[fixes/mac-stream](../fixes/mac-stream/README.md).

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
