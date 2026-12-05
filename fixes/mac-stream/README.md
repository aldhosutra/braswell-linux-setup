# mac-stream

Show a Mac's screen (and sound) on this PC's display, typically a TV, with
[Sunshine](https://github.com/LizardByte/Sunshine) on the Mac and [Moonlight](https://moonlight-stream.org) here.
One command on the Mac starts everything over SSH, the same way as [deskflow-link](../deskflow-link/README.md)'s
`b20e-link`; closing it undoes everything.

View only, in practice: you keep using the Mac's own keyboard and mouse (or Deskflow). Sunshine on macOS has no
virtual gamepad, so controllers plugged into this PC do not reach Mac games.

| Part | Where | What it does |
|---|---|---|
| `mac-stream` | this PC, `~/.local/bin` | runs Moonlight full screen on the desktop, pairs, reports the TV's mode, waits for the stream to end |
| `b20e-stream` | the Mac, e.g. `~/bin` | switches the screen to 16:9, starts Sunshine, routes sound, pauses AWDL, pairs, and drives `mac-stream` over SSH |
| `b20e-screen.m` | source kept on this PC, built on the Mac | a virtual 16:9 screen the Mac's built-in display mirrors while streaming (no black bars) |

## What to install

### On this PC (Debian 13)

| Package | Why |
|---|---|
| `flatpak`, with the Flathub remote | Moonlight comes from Flathub |
| `com.moonlight_stream.Moonlight` (Flathub) | plays the stream |
| `i965-va-driver` | hardware decoding on Braswell / Cherry Trail (the Flatpak itself only ships `iHD`, which does not support this GPU) |
| `openssh-server` | the Mac starts and stops the stream over SSH |
| `x11-xserver-utils` (`xrandr`), `curl` | reading the TV's mode, asking Sunshine for its ID |
| `vainfo` (optional) | checking hardware decoding |

Also needed: an X11 desktop logged in on `:0` and a systemd user session (Debian's defaults with auto-login).

### On the Mac (Apple Silicon; tested on an M1 MacBook Air)

| What | Install | Why |
|---|---|---|
| Homebrew | see [brew.sh](https://brew.sh) | installs the rest; also installs the Xcode command-line tools |
| Xcode command-line tools | `xcode-select --install` (if Homebrew did not) | `clang`, to build the 16:9 screen helper |
| Sunshine | `brew tap LizardByte/homebrew`, `brew trust lizardbyte/homebrew` (if your Homebrew asks), `brew install sunshine` | streams the screen and sound |
| BlackHole 2ch | `brew install --cask blackhole-2ch`, then `sudo killall coreaudiod` (or log out and in) | a virtual sound device Sunshine records from |
| SwitchAudioSource | `brew install switchaudio-osx` | switches the Mac's sound to BlackHole while streaming, and back |
| An SSH key for this PC | as for `b20e-link`: `ssh-keygen -t ed25519`, `ssh-copy-id you@your-pc` | `b20e-stream` runs commands here without a password |

`nc`, `curl`, `ifconfig`, `route` and `ipconfig` come with macOS. Not needed: BetterDisplay, displayplacer or any
other display app (`b20e-screen` does that part).

If `sunshine` stops at start with `Library not loaded`, install what `brew missing sunshine` lists (seen:
`curl`, `miniupnpc`), or `brew reinstall --build-from-source sunshine`.

## Setup

### This PC

```
sudo apt install flatpak i965-va-driver openssh-server x11-xserver-utils curl vainfo
flatpak remote-add --user --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
flatpak install --user -y flathub com.moonlight_stream.Moonlight
flatpak override --user --env=LIBVA_DRIVERS_PATH=/run/host/usr/lib/x86_64-linux-gnu/dri \
    --env=LIBVA_DRIVER_NAME=i965 com.moonlight_stream.Moonlight
cp mac-stream ~/.local/bin/
mkdir -p ~/.local/share/mac-stream && cp b20e-stream b20e-screen.m ~/.local/share/mac-stream/   # the Mac updates from here
```

The override works because the Flatpak may read the system's `/usr` (`host-os:ro`).

### The Mac

With the table above installed, and `~/.config/b20e-link` holding `you@your-pc` (shared with `b20e-link`):

```
mkdir -p ~/bin
scp you@your-pc:.local/share/mac-stream/b20e-stream ~/bin/
grep -q 'HOME/bin' ~/.zshrc || echo 'export PATH="$HOME/bin:$PATH"' >> ~/.zshrc
b20e-stream update        # builds the 16:9 screen helper into ~/.local/share/b20e-stream/
b20e-stream               # stream; Control-C or closing the window stops it
```

The first `b20e-stream` also creates a Sunshine web login (kept in `~/.config/b20e-stream`, readable only by you;
if you made one in the browser already, it asks for it once), sets Sunshine's audio to BlackHole and pairs with this
PC by itself. macOS asks, once: allow **Screen Recording** for Terminal (then run it again), and incoming
connections for Sunshine if the firewall is on.

## Commands

| Command | What it does |
|---|---|
| `b20e-stream` | stream, and stay open as the session: Control-C, closing the window, or the stream ending on the TV all stop everything |
| `b20e-stream start` | the same start, then return (for scripts) |
| `b20e-stream stop` | end the stream and undo what start changed: screen, sound, AWDL, and Sunshine if it started it; also the fix after a crash (below) |
| `b20e-stream status` | Sunshine, the 16:9 screen, sound output and AWDL here, the stream there; says when something is left over |
| `b20e-stream pair` | pair again (start does it when needed) |
| `b20e-stream update` | replace the Mac's copy with the one in `~/.local/share/mac-stream/` on this PC (checks it first), and rebuild `b20e-screen` when its source changed |
| `b20e-stream help` | the list of commands |
| `mac-stream start HOST` / `stop` / `status` / `pair HOST PIN` / `mode` / `wait` | this PC's side; `b20e-stream` runs these |

Settings on this PC, from the environment of the SSH session (rarely needed): `MAC_STREAM_CODEC` (`HEVC`, or
`H.264`), `MAC_STREAM_BITRATE` in Kbps (default 10000 up to 720p, else 15000).

## If a stream did not end properly

A normal end (Control-C, closing the window, the TV ending it, `stop`) undoes everything. After a crash, `kill -9`,
a force-quit Terminal or a restart in the middle, run **`b20e-stream stop`**; `b20e-stream status` says when
something is left over. Besides undoing what it recorded, `stop` repairs what it finds:

| Left behind | What `stop` does |
|---|---|
| The Mac's sound still on BlackHole (no sound) | back to the output used before; with no record of it (after a restart), to the built-in speakers |
| AirDrop/Handoff (AWDL) off | turns it on (asks for the password unless the sudoers line is set) |
| The 16:9 screen still on | ends every `b20e-screen` process; the built-in display returns by itself |
| Sunshine started by `b20e-stream` | quits it, but only if the saved process is still Sunshine (process IDs are reused after a restart) |
| The stream still on the TV | `mac-stream stop` over SSH; if this PC cannot be reached, run `mac-stream stop` on it |

The 16:9 screen and AWDL in a session also undo themselves when the session dies: the virtual screen exists only
while `b20e-screen` runs, and AWDL's root helper turns it back on when the session's process is gone. The records
of the previous sound output and of AWDL are kept in `~/.local/state/b20e-stream/` so they survive a restart.

## Why these settings

Measured on one Braswell box (J3710-class, HD 405) on 5 GHz Wi-Fi, streaming an M1 MacBook Air through the router:

| Change | Before | After |
|---|---|---|
| Hardware decoding: point the Flatpak at the system's `i965` driver | decoding on the CPU | 1.3 to 2.3 ms per frame |
| Stream the TV's own mode (here 1280x720 at 60 Hz) instead of 1080p | 53 of 60 frames shown (scaling down costs this GPU frames) | 59 |
| Pause AWDL (AirDrop, Handoff) on the Mac while streaming | pings to the Mac up to 97 ms, 4.6% of frames late | up to 11 ms, 0.1% to 1.2% |
| HEVC instead of H.264 | a freeze about every 4 s: the Mac's H.264 encoder breaks its own reference-frame limit, the decoder rejects the frame and waits for a keyframe | no decode errors |
| Virtual 16:9 screen in the TV's mode, mirrored by the built-in display | a 16:10 MacBook picture with black bars left and right | full screen |

With all of these: about 4 ms network latency, 59 frames per second shown, no regular freezes. Wi-Fi on both ends
was strong (-40 and -47 dBm, same 5 GHz channel); Ethernet was not needed.

## AWDL and the password

Pausing AWDL needs `sudo`, so streaming asks for the Mac's password; in a session a small root helper turns AWDL
back on when the session ends, however it ends. AirDrop, Handoff and Universal Control are off meanwhile. To skip
the password, allow only those two commands (`sudo visudo -f /etc/sudoers.d/b20e-stream`, one line):

```
YOUR_USER ALL=(root) NOPASSWD: /sbin/ifconfig awdl0 down, /sbin/ifconfig awdl0 up
```

## The 16:9 screen

A MacBook's screen is 16:10 and has no 16:9 modes, so a resolution switch cannot remove the bars. `b20e-screen`
creates a virtual screen in the TV's mode (asked from this PC with `mac-stream mode`) and has the built-in display
mirror it; Sunshine then sends a 16:9 picture. The Mac's own screen shows bars meanwhile. The virtual screen exists
only while `b20e-screen` runs, so when it ends, for any reason, macOS puts the built-in display back. It uses
CGVirtualDisplay, an undocumented macOS API (the one BetterDisplay and DeskPad use), so a macOS update may break
it; `b20e-stream` then streams with bars and says so. Quit other virtual-display apps before streaming.

## How pairing works

Moonlight asks to pair with a PIN that `b20e-stream` picks; `b20e-stream` gives Sunshine the same PIN through its
web API on `localhost`. Newer Sunshine lists waiting requests (`GET /api/pin`) and wants the request's
`pairing_id` with the PIN; older Sunshine takes the PIN alone. Both are handled. `mac-stream` counts a host as paired
when Moonlight saved a server certificate for the Sunshine with that unique ID, so a new IP address for the Mac
does not mean pairing again.

## Known limits

- About 1% of frames can still be lost on Wi-Fi; Moonlight recovers within a frame or two.
- Moonlight cannot raise its render thread's priority inside the Flatpak (a warning in its log); no visible effect
  was found.
- Moonlight writes its log to the user journal, under `app-flatpak-com.moonlight_stream.Moonlight-*.scope`; the
  stream's statistics (`Global video stats`) appear there when a stream ends.

## Removing it

On the Mac: `b20e-stream stop`; delete `~/bin/b20e-stream`, `~/.config/b20e-stream`,
`~/.local/share/b20e-stream` and `~/.local/state/b20e-stream`; remove `/etc/sudoers.d/b20e-stream` if you made it; optionally
`brew uninstall sunshine switchaudio-osx` and `brew uninstall --cask blackhole-2ch`. To unpair, remove the client in
Sunshine's web page (Clients). Here: `rm ~/.local/bin/mac-stream`, `rm -r ~/.local/share/mac-stream`,
`flatpak override --user --reset com.moonlight_stream.Moonlight`, `flatpak uninstall --user com.moonlight_stream.Moonlight`.
