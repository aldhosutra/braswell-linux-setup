# pegasus-games

Retro games and Steam in one controller-friendly launcher, with box art downloaded by itself.

| Part | What | Why this one |
|---|---|---|
| PlayStation | [DuckStation](https://www.duckstation.org/) (Flatpak) | Full speed here. In RetroArch, Beetle PSX was too slow on the J3710 and PCSX ReARMed stuck on loading |
| DS, GBA, SNES | RetroArch (Flatpak) with melonDS DS, mGBA, Snes9x | The Flatpak can download any core; Debian's RetroArch cannot |
| Launcher | [Pegasus](https://pegasus-frontend.org/) with the [Reprise](https://github.com/ilyasturki/pegasus-theme-reprise) theme | Light, works with a gamepad. The newer GitHub build; the Flathub one is old and sandboxed |
| Artwork | [Skyscraper](https://github.com/Gemba/skyscraper), built from source | Writes Pegasus metadata directly; no Debian package |

## How it works

`pegasus-launch` replaces the plain Pegasus menu entry. Each start it:

1. Compares each system's game files with the list from last time (under 0.1 s). Nothing changed: Pegasus opens at once.
2. For a system that changed, it shows a "Downloading artwork" progress window and runs Skyscraper, which looks up only
   games not in its cache and writes `metadata.pegasus.txt` and `media/` into that ROM folder. Offline or failed: Pegasus
   still opens, and it tries again next time. Log: `~/.local/state/pegasus-launch/last-scrape.log`.
3. Writes the Steam collection from Steam's own files, skipping Proton, the Steam Linux Runtimes and the
   redistributables. Pegasus's built-in Steam scan is turned off, because it shows Steam Linux Runtime 4.0 as a game.
   Cover, logo and background come from Steam's local cache. Summary, description, release date, developer, genres
   and 4 screenshots come from the Steam store (no key needed), downloaded once per new game into
   `~/.local/share/pegasus-launch/steam/` with the same progress window; a game that fails is tried again next time.
   Steam games start through `pegasus-launch steam-game APPID`, which hands the game to Steam in the background and
   returns when the game ends, so Pegasus comes back without quitting Steam. If Pegasus closes first, it stops waiting.

Every retro game gets a description and screenshot from Skyscraper.

## Install

The ROM folder (default `/mnt/steam-sd/ROM`, see [docs/steam.md](../../docs/steam.md) for the card) needs these
folders; empty ones are fine:

```
Nintendo DS/   Nintendo GBA/   Nintendo SNES/   Sony PlayStation/   BIOS/
```

PlayStation games as `.cue` + `.bin`, `.chd` or `.pbp`; DuckStation and RetroArch need real BIOS files in `BIOS/`
(not included). Then, as your own user:

```
sudo apt install flatpak git zenity build-essential qmake6 qt6-base-dev libqt6sql6-sqlite
fixes/pegasus-games/pegasus-setup install            # or: install /path/to/ROM
```

It downloads the Flatpaks, the three cores (libretro buildbot), the latest Pegasus build and Reprise, and builds
Skyscraper 3.21.2 (source pinned by SHA-256; about 10 minutes on a J3710). Running it again is safe.

Then, by hand:

1. **ScreenScraper login** (recommended; it matches games by checksum, so odd file names work). Make a free account at
   screenscraper.fr with a password you use nowhere else, and in `~/.skyscraper/config.ini` change
   `;userCreds="USER:PASSWORD"` to `userCreds="you:yourpassword"`. The file is readable only by you. Without it,
   TheGamesDB is used, which goes by name and misses some games. The login is kept in plain text on purpose: GNOME
   Keyring stays locked after an automatic login, so a background scrape would stop at a password window.
2. **RetroArch**: Settings > Directory > System/BIOS to the `BIOS/` folder; Settings > Video > Threaded Video on.
3. **DuckStation**: in its first-run wizard, BIOS folder `BIOS/`; Graphics renderer OpenGL or Vulkan at 1x.
4. **DS speed**: melonDS DS core options: CPU Emulation > JIT Recompiler on; Video > Render Mode Software, Threaded
   Software Renderer on. Heavy 3D games still slow down.
5. Open **Pegasus** from the menu; choose Reprise in Settings > Theme if it is not already.

Switched to ScreenScraper after a TheGamesDB run? Redo everything once:
`for p in nds gba snes psx; do Skyscraper -p $p -s screenscraper --refresh; Skyscraper -p $p; done`

## Changing it

- Another system: add a line to `SYSTEMS` in `pegasus-setup` and to `SYS` in `pegasus-launch`, then install again.
- Another emulator or core: change its launch command in the block between the `pegasus-setup` markers in
  `~/.skyscraper/config.ini`; it is rewritten by the next install.
- Updates: `flatpak update --user` (DuckStation's own updater says "Missing APPIMAGE": that is for the AppImage only);
  the theme with `git pull` in its folder.

## Undo

`fixes/pegasus-games/pegasus-setup undo` removes Pegasus, the theme, Skyscraper, `pegasus-launch` and its menu entry,
the config block, and puts Pegasus's game folders and Steam scan back. Kept: downloaded Steam details, Flatpaks, cores, ROMs and their
artwork, and `~/.skyscraper` (cache and login).

## Tested

Made by hand on the [tested machine](../../tested/ervpes-b20e.md) in December 2026, then written down here: DuckStation
runs Mega Man Legends 2 well; all five test games matched on ScreenScraper. `pegasus-setup` itself has only run with
fakes in the unit tests; `pegasus-launch` is the copy in use on that machine.
