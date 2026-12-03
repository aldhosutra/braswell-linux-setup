# gp200-gamepad (`gp200-setup`, `gamepad-fix`)

NYK Rogue GP200 over Bluetooth in Xbox mode. It claims to be a Microsoft pad (`045e:02e0`, firmware 9.03) and is not
one: **never install Microsoft firmware on it.** Software cannot tell it from a real pad, so `setup` leaves this manual.

```
sudo apt install git make gcc dkms linux-headers-amd64
sudo ./gp200-setup install          # or: install MAC
# reboot
gamepad-fix --repair                # pairs it with bonding and trusts it; no root
```

To find the MAC, put the pad in Xbox pairing mode and run `bluetoothctl --timeout 30 scan on`. The address is kept in
`/etc/gamepad-fix.conf` on your PC and is not part of this repository.

Installed: [xpadneo](https://github.com/atar-axis/xpadneo) v0.10.5 through DKMS (downloaded, commit checked), quirk 7
for this pad, no rumble on connect, `disable_ertm=Y` (not proven necessary), xpadneo loaded at boot, and `gamepad-fix`
with a **Fix Gamepad** menu entry.

## Good to know

- "Connected" is not enough: if the log says `Rejected connection from !bonded device`, run `gamepad-fix`.
- The driver takes 20 to 25 seconds after connecting to switch to xpadneo. Wait before judging buttons.
- Turn the pad off with its own button. Disconnecting from the PC broke the pairing twice.
- If the pad is connected but stuck, `gamepad-fix` offers to force-disconnect it from the PC; if that fails, it turns
  Bluetooth off and on. It then reconnects, or re-pairs. `gamepad-fix --disconnect` is the quick reset: it drops the pad,
  waits for its Xbox button, and re-pairs only if the PC rejects the pad again at once ("Authentication Failure":
  on this pad a PC-side disconnect sometimes breaks the pairing).
- Firefox shows X and Y swapped, although the Linux codes are right. Steam works, and rumble works and stops.
- Mid-game drops may come from the Wi-Fi/Bluetooth combo card: see `wifi-power-save`, or try `wifi-fix reset`.

**Tested on hardware:** the driver and these settings, installed by hand. **Not tested:** `gp200-setup` itself, and the
re-pairing and the force-disconnect in `gamepad-fix` (only against a fake `bluetoothctl`).
