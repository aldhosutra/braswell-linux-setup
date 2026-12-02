# Instructions for agents

Read README.md first. This repository contains independent fixes; each one decides for itself whether it applies.

## Rules

- **Never bypass a refusal.** Do not edit checks, constants, records or state files to make a machine pass. If
  something refuses, report the reason and stop.
- **Ask the user before** every `apply`, `undo`, HDMI `dump`/`test`/`restore`, gamepad `install`, every `waydroid-setup` command, every `deskflow-link` or Tailscale change, and every reboot. Never reboot without a yes.
- The HDMI fix can black out a device with a real built-in screen. Say that the screen may be dark and that unsaved
  work will be lost. Only the user can see the picture; never run `confirm` on a guess.
- Never ask for a password. Use `pkexec` (desktop pop-up) or have the user run the `sudo` command.
- A reboot ends your session. Record progress first and tell the user how to come back.
- For `waydroid-setup arm` and `strict off`, explain the trade-off in its README first; each needs its own yes. Do not
  patch apps or bypass their protection.
- Do not upload dumped tables, logs, disk IDs or network details.
- Go by `check`, not by PC model or CPU. `tested/` is a record, never a reason to act. One exception:
  HDMI `restore` accepts a saved table only if its hash and the BIOS are the proven ones. Never add to `PROVEN`
  without a hardware test.

## Setting up a machine

1. Let pending updates finish first. If the kernel was updated, reboot before starting.
2. `./setup report` and `./setup check`. Explain each result to the user.
3. With consent, `sudo ./setup apply` the fixes marked `needed`. `unused-broadcom-wl` takes effect after a reboot.
   For a reinstall, follow `docs/fresh-install.md`.
4. If `hdmi-ghost-edp` is `manual` and the symptoms match, follow the HDMI procedure below.
5. After rebooting, run `./setup check` and `report` again, and have the user test sound, Wi-Fi, Bluetooth pairing,
   suspend and a video. Do not call anything working that was not tested.

## HDMI procedure (in `fixes/hdmi-ghost-edp/`)

1. `./braswell-hdmi-fix check` and `status`. Any `FAIL` line: stop. Before a dump exists, the `todo` line is expected.
2. With consent: `sudo ./braswell-hdmi-fix dump`. User reboots, leaves GRUB alone, dark screen for about 3 minutes.
3. `sudo ./braswell-hdmi-fix check` must report `dump shows the ghost eDP fault`. Otherwise stop.
4. With consent: `sudo ./braswell-hdmi-fix test`. User reboots. With a picture, they have 5 minutes for
   `sudo ./braswell-hdmi-fix confirm`; without one the PC returns by itself (up to 14 minutes if the driver stalls).
5. After `confirm`, check `xrandr`, `glxinfo -B` (Accelerated: yes) and play a sound.
6. With consent: `sudo ./braswell-hdmi-fix apply`, then a normal reboot and the same checks.
7. Recovery: GRUB entry **Safe display (nomodeset)**; `sudo ./braswell-hdmi-fix undo` removes everything.

## Changing the code

Standard library only. A new fix is `fixes/<name>/fix.py` with `check()`, `apply()` and `undo()`; detect the fault or
component, refuse when unsure, record what you change, and add tests. The HDMI `patch()` must stay a pure function.
Never commit vendor tables, Bluetooth addresses, Google device IDs or ARM translation files. Widen a check only with hardware evidence. Keep "tested" claims honest. Run
`python3 -m unittest discover tests`. `CLAUDE.md` is a symlink to this file.
