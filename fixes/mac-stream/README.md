# mac-stream

Show a Mac's screen (and sound) on this PC's display, typically a TV, with
[Sunshine](https://github.com/LizardByte/Sunshine) on the Mac and [Moonlight](https://moonlight-stream.org) here.
One command on the Mac starts everything over SSH, the same way as [deskflow-link](../deskflow-link/README.md)'s
`b20e-link`; closing it undoes everything.

View only, in practice: you keep using the Mac's own keyboard and mouse (or Deskflow). Sunshine on macOS has no
virtual gamepad, so controllers plugged into this PC do not reach Mac games.

| Part | Where | What it does |
|---|---|---|
| `mac-stream` | this PC, `~/.local/bin` | runs Moonlight full screen on the desktop, pairs, reports, waits for the stream to end |
| `b20e-stream` | the Mac, e.g. `~/bin` | starts Sunshine, routes sound, pauses AWDL, pairs, and drives `mac-stream` over SSH |

## Why these settings

Measured on one Braswell box (J3710-class, HD 405) on 5 GHz Wi-Fi, streaming an M1 MacBook Air through the router:

| Change | Before | After |
|---|---|---|
| Hardware decoding: point the Flatpak at the system's `i965` driver | the Flatpak only ships `iHD`, which does not support this GPU: decoding on the CPU | 1.3 to 2.3 ms per frame |
| Stream the TV's own mode (here 1280x720 at 60 Hz) instead of 1080p | 53 of 60 frames shown (scaling down costs this GPU frames) | 59 |
| Pause AWDL (AirDrop, Handoff) on the Mac while streaming | pings to the Mac up to 97 ms, 4.6% of frames late | up to 11 ms, 0.1% to 1.2% |
| HEVC instead of H.264 | a freeze about every 4 s: the Mac's H.264 encoder breaks its own reference-frame limit, the decoder rejects the frame and waits for a keyframe | no decode errors |

With all four: about 4 ms network latency, 59 frames per second shown, no regular freezes. Wi-Fi on both ends was
strong (-40 and -47 dBm, same 5 GHz channel); Ethernet was not needed.

## On this PC

```
flatpak install --user -y flathub com.moonlight_stream.Moonlight
flatpak override --user --env=LIBVA_DRIVERS_PATH=/run/host/usr/lib/x86_64-linux-gnu/dri \
    --env=LIBVA_DRIVER_NAME=i965 com.moonlight_stream.Moonlight
cp mac-stream ~/.local/bin/
mkdir -p ~/.local/share/mac-stream && cp b20e-stream ~/.local/share/mac-stream/   # the Mac updates from here
```

The override works because the Flatpak may read the system's `/usr` (`host-os:ro`); it needs the `i965` driver
installed on the system (`i965-va-driver`, Debian's default on this GPU; check with `vainfo`). `mac-stream` needs
`openssh-server` like `deskflow-link`, and a desktop logged in on `:0`.

Settings, from the environment of the SSH session (rarely needed): `MAC_STREAM_CODEC` (`HEVC`, or `H.264`),
`MAC_STREAM_BITRATE` in Kbps (default 10000 up to 720p, else 15000).

## On the Mac

The same SSH setup as `b20e-link` (key copied, `~/.config/b20e-link` holding `you@your-pc`); skip what is done.

```
brew tap LizardByte/homebrew && brew install sunshine
brew install --cask blackhole-2ch        # sound: Sunshine records from this device
brew install switchaudio-osx             # lets b20e-stream switch the Mac's output and back
sudo killall coreaudiod                  # loads BlackHole; or log out and in
scp you@your-pc:.local/share/mac-stream/b20e-stream ~/bin/
```

If `sunshine` stops at start with `Library not loaded`, install what `brew missing sunshine` lists (seen:
`miniupnpc`), or `brew reinstall --build-from-source sunshine`.

Then just run **`b20e-stream`**. The first time it also creates a Sunshine web login (kept in
`~/.config/b20e-stream`, readable only by you; if you made one in the browser already, it asks for it once),
sets Sunshine's audio to BlackHole and pairs with this PC by itself. macOS asks twice, once: allow **Screen
Recording** for Terminal (then run it again), and incoming connections for Sunshine if the firewall is on.

| Command | What it does |
|---|---|
| `b20e-stream` | stream, and stay open as the session: Control-C, closing the window, or the stream ending on the TV all stop everything |
| `b20e-stream start` | the same start, then return (for scripts) |
| `b20e-stream stop` | end the stream and undo what start changed: sound back, AWDL back on, Sunshine quit if it started it |
| `b20e-stream status` | Sunshine here, the stream there |
| `b20e-stream pair` | pair again (start does it when needed) |
| `b20e-stream update` | replace the Mac's copy with the one in `~/.local/share/mac-stream/` on this PC (checks it first) |
| `b20e-stream help` | the list of commands |

Pausing AWDL needs `sudo`, so streaming asks for the Mac's password; in a session a small root helper turns AWDL
back on when the session ends, however it ends. AirDrop, Handoff and Universal Control are off meanwhile. To skip
the password, allow only those two commands (`sudo visudo -f /etc/sudoers.d/b20e-stream`, one line):

```
YOUR_USER ALL=(root) NOPASSWD: /sbin/ifconfig awdl0 down, /sbin/ifconfig awdl0 up
```

## How pairing works

Moonlight asks to pair with a PIN that `b20e-stream` picks; `b20e-stream` gives Sunshine the same PIN through its
web API on `localhost`. Newer Sunshine lists waiting requests (`GET /api/pin`) and wants the request's
`pairing_id` with the PIN; older Sunshine takes the PIN alone. Both are handled. `mac-stream` counts a host as paired
when Moonlight saved a server certificate for the Sunshine with that unique ID, so a new IP address for the Mac
does not mean pairing again.

## Known limits

- The picture keeps the Mac's shape. A MacBook's 16:10 screen on a 16:9 TV leaves black bars left and right.
- About 1% of frames can still be lost on Wi-Fi; Moonlight recovers within a frame or two.
- Moonlight cannot raise its render thread's priority inside the Flatpak (a warning in its log); no visible effect
  was found.
- Moonlight writes its log to the user journal, under `app-flatpak-com.moonlight_stream.Moonlight-*.scope`; the
  stream's statistics (`Global video stats`) appear there when a stream ends.

## Removing it

On the Mac: `b20e-stream stop`, delete `~/bin/b20e-stream` and `~/.config/b20e-stream`, and remove
`/etc/sudoers.d/b20e-stream` if you made it. Here: `rm ~/.local/bin/mac-stream`, `rm -r ~/.local/share/mac-stream`,
`flatpak override --user --reset com.moonlight_stream.Moonlight`, `flatpak uninstall --user com.moonlight_stream.Moonlight`.
To unpair, remove the client in Sunshine's web page (Clients).
