# waydroid-x11 (`waydroid-setup`, `android-x11`)

Android with Google Play on an X11 desktop, for light games. Waydroid needs Wayland; here a small compositor (Weston)
runs as an ordinary X11 window, so the login and display setup stay as they are. Debian 13 based systems only.

```
sudo ./waydroid-setup install
sudo waydroid init -s GAPPS          # about 1 GB; LineageOS 20 (Android 13)
```

Then start **Android (Full Screen)** or **Android (Windowed)** from the menu. Closing the window stops Android.
From a terminal: `android-x11 [--window | --app PACKAGE | --stop]`.

For Google Play, [register the device](https://docs.waydro.id/faq/google-play-certification) with the number this prints
while Android is open, wait a few minutes and restart Android. The number identifies your device; keep it private.

```
sudo waydroid shell -- sh -c "sqlite3 /data/data/*/*/gservices.db 'select value from main where name = \"android_id\";'" | cat
```

Keep the `| cat`: a check run without it lost its output file here (cause not proven).

Installed: Waydroid from Debian backports (no third-party script), Weston, three binder devices loaded at boot, ufw rules
for `waydroid0` if ufw is active, the launcher, and a helper that announces game controllers. LXC's own unused bridge is
disabled if LXC was not there before.

## Optional, each with a trade-off

**Gamepad.** With Android open: `waydroid prop set persist.waydroid.uevent true`, then restart Android. The launcher then
announces a pad that is already connected, and later ones announce themselves. Trade-off: Android can read other input
devices plugged in while it is open, such as a new keyboard.

**ARM-only games.** `sudo ./waydroid-setup arm houdini` (or `ndk`, or `none`). These are closed-source files from an
unofficial GitHub copy, downloaded when you run it, never stored here. The hash proves the file is the one used on the
tested PC, not that it is safe. The part that registers ARM handlers in the host kernel is left out.

**Apps that crash in `libpairipcore.so` at start.** `sudo ./waydroid-setup strict off` starts Android without
`no_new_privs`, as real devices do ([report](https://github.com/felipeoes/waydroid-manager/pull/68)). Apps are not
modified, and their licence checks still run. Trade-off: a malicious app can more easily become root inside Android, and
Waydroid's container has no AppArmor profile, so that is a smaller step to the host. Seccomp stays on. Use only
apps you trust; `strict on` reverts it. After a Waydroid upgrade, restart `waydroid-container.service`.
This repository does not patch apps or remove their protection.

Undo everything: `sudo ./waydroid-setup undo`. Packages and Android data stay.

## Good to know

- Weston's own `--fullscreen` drew 1024x600 inside a 1280x720 window, so the launcher sets the size itself.
- Waydroid's app icons fail silently while Android is closed. The launcher points them at `android-x11 --app`.
- "No sound" was Android's media volume at 5 of 15. With Android open:
  `sudo waydroid shell -- cmd media_session volume --stream 3 --set 15 | cat`
- Android only sees a pad that connects, or is announced, after it has booted.
- Resizing during a game can bring up "Tap to restart this app". Resize first.
- Games with x86 code run much better. Play Store does not say which;
  `sudo waydroid shell -- dumpsys package NAME | cat` shows `primaryCpuAbi`.

| Game | What was seen |
|---|---|
| Shattered Pixel Dungeon 4.0.3 | Native `x86_64`, much smoother than Gambonanza, gamepad works |
| Gambonanza 1.5.2 | ARM only. Crashed with houdini and ndk; with houdini and `strict off` it runs: slow to load, playable, not smooth |
| Balatro | Not found in Play Store by the tester, cause unknown |

**Tested on hardware:** these settings and scripts, made by hand under `~/.local/bin`, with the result surviving one
reboot (the gamepad helper came later). `arm` unpacks the same files that were installed by hand. **Not tested:**
`waydroid-setup` itself (only with fakes), the launcher and menu entries at their paths here, and `ndk` with a game
other than Gambonanza.
