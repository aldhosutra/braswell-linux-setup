# Fresh install checklist

For the machine in [tested/ervpes-b20e.md](../tested/ervpes-b20e.md) after reinstalling. On any other machine, follow
`./setup check` instead. **This whole sequence has not been run on a fresh install yet**; keep a live USB at hand.

**Before wiping:** copy the patched display table (`/lib/firmware/i915/vbt-b20e.bin` or `braswell-hdmi-fix.bin`)
somewhere off the PC, and check the copy with `sha256sum`: it must start with `e4c92f4b9bd6d153`. It is not in this
repository, because it contains vendor firmware data. The SteamSD card keeps its content as long as you do not let the
installer format it.

1. Boot the installer with `nomodeset`, install, boot the new system with `nomodeset`. No Wi-Fi? Use Ethernet or USB
   tethering, or copy this repository from a USB stick. Wi-Fi gone after a reboot: shut down, unplug 30 seconds.
2. Install updates and reboot. Then:
   ```
   sudo apt install git
   git clone https://github.com/aldhosutra/braswell-linux-setup && cd braswell-linux-setup
   ./setup report && ./setup check
   ```
3. Take the SD card out, then `sudo ./setup apply smart-without-drives`. (The check treats a card in the USB reader
   as a disk and would skip this fix.) Put the card back.
4. `sudo ./setup apply all`. It installs only what `check` calls `needed`.
5. Display, with the saved table and an unchanged BIOS (`BSW_0128_0103`):
   ```
   sudo fixes/hdmi-ghost-edp/braswell-hdmi-fix restore /path/to/saved-table.bin
   ```
   Reboot. No picture: choose **Safe display (nomodeset)** in GRUB, then `sudo .../braswell-hdmi-fix undo`.
   Without the table, or after a BIOS update, use the longer
   [dump, test, confirm, apply](../fixes/hdmi-ghost-edp/README.md) path.
6. Gamepad: [fixes/gp200-gamepad](../fixes/gp200-gamepad/README.md), then reboot and `gamepad-fix --repair`.
7. Steam: [steam.md](steam.md).
8. Optional, Android games: [fixes/waydroid-x11](../fixes/waydroid-x11/README.md).
9. Optional, remote access: [fixes/vnc-tailscale](../fixes/vnc-tailscale/README.md) first (it sets up Tailscale),
   then a Mac's keyboard and mouse with [fixes/deskflow-link](../fixes/deskflow-link/README.md), and its screen on
   the TV with [fixes/mac-stream](../fixes/mac-stream/README.md) (uses the same SSH setup).
10. Optional, retro games and a launcher: [fixes/pegasus-games](../fixes/pegasus-games/README.md) (after step 7, so
    the SD card is mounted; the ROMs, BIOS files and artwork on it are found again).
11. Run `./setup check` again, and test picture, sound, Wi-Fi, Bluetooth, gamepad and video.

Done by hand and deliberately not automated: nothing formats the SD card, edits the BIOS or reboots for you.
