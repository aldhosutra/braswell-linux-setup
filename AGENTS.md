# Instructions for agents

This repository repairs one specific fault: an Intel Braswell/Cherry Trail PC that shows NO SIGNAL on HDMI unless
booted with `nomodeset`, because its VBT declares a non-existent eDP panel. Read README.md first.

## Rules

- **Never bypass a refusal.** Do not edit checks, constants or state files to make a machine pass. On a device with a
  real eDP panel this fix can black out the screen. If it refuses, report the reason and stop.
- **Ask the user before** `dump`, `test`, `apply`, `undo` and every reboot. Say that the screen may be dark and that
  unsaved work will be lost. Never reboot for them without a yes.
- You cannot see their screen. Only the user can say whether the picture works; never run `confirm` on a guess.
- Never ask for a password. Use `pkexec` (desktop pop-up) or have the user run the `sudo` command.
- A reboot ends your session. Record progress first and tell the user how to come back.
- Do not upload the dumped VBT or logs.

## Procedure

1. `./braswell-hdmi-fix check` and `status`. Any `FAIL` line: stop. Before a dump exists, the remaining `todo` line
   is expected.
2. With consent: `sudo ./braswell-hdmi-fix dump`. User reboots, leaves GRUB alone, screen is dark for about 3 minutes.
3. `sudo ./braswell-hdmi-fix check` must report `dump shows the ghost eDP fault`. Otherwise stop.
4. With consent: `sudo ./braswell-hdmi-fix test`. User reboots. With a picture, they have 5 minutes for
   `sudo ./braswell-hdmi-fix confirm`; without one the PC returns by itself (up to 14 minutes if the driver stalls).
5. After `confirm`, check `xrandr`, `glxinfo -B` (Accelerated: yes) and play a sound.
6. With consent: `sudo ./braswell-hdmi-fix apply`, then a normal reboot and the same checks.
7. Recovery: GRUB entry **Safe display (nomodeset)** after `apply`; `sudo ./braswell-hdmi-fix undo` to remove it all.

## Changing the code

Standard library only. `patch()` must stay a pure function. Run `python3 -m unittest discover tests`. Widen a check
only with evidence from real hardware, and add a synthetic test; never commit vendor tables. Keep the README status
honest about what was tested. `CLAUDE.md` is a symlink to this file.
