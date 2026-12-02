# deskflow-link

Use a Mac's keyboard and mouse on this PC with [Deskflow](https://github.com/deskflow/deskflow): the Mac is the
server, this PC the client. Made for a PC that often runs with no Mac around, so it costs next to nothing then.

| Mode | How it starts | Cost while no Mac is around |
|---|---|---|
| **Manual** (recommended) | `b20e-link` on the Mac, over SSH | none: nothing runs |
| Watcher | at login, `deskflow-link autostart on HOST` | about 0.16 s CPU per minute on a J3710 |

Both can be installed together; `b20e-link` replaces a running watcher.

## On this PC

```
sudo apt install deskflow openssh-server xdotool
cp deskflow-link deskflow-type ~/.local/bin/
mkdir -p ~/.local/share/deskflow-link && cp b20e-link ~/.local/share/deskflow-link/   # the Mac updates from here
```

Open the Deskflow window once, set it to client, connect to the Mac and accept its fingerprint. Then close the
window (it must not run next to `deskflow-link`). `deskflow-link` copies that configuration and its TLS trust.

Optional watcher: `deskflow-link autostart on my-mac.local` (from the next login), `deskflow-link start my-mac.local`
(now). Turn it off with `deskflow-link autostart off` and `deskflow-link stop`.

## On the Mac

Deskflow set up as server; Remote Login not needed on the Mac.

```
[ -f ~/.ssh/id_ed25519 ] || ssh-keygen -t ed25519
ssh-copy-id you@your-pc               # password once; after that b20e-link runs without one
mkdir -p ~/bin ~/.config
scp you@your-pc:.local/share/deskflow-link/b20e-link ~/bin/
echo you@your-pc > ~/.config/b20e-link
grep -q 'HOME/bin' ~/.zshrc || echo 'export PATH="$HOME/bin:$PATH"' >> ~/.zshrc
```

**`b20e-link`** is the easy way: it connects (opening Deskflow if needed and waiting for its server), then stays open
as the keyboard window. Keep that window in front while you use this PC: Deskflow carries the mouse, and whenever
macOS blocks Deskflow's keyboard, the keys go through this window instead (see below). When nothing blocks, Deskflow
takes the keys first, so nothing is typed twice. If anything fails (this PC unreachable, Deskflow not up yet, SSH
dropped), it keeps retrying with a countdown ("Retrying in 6s"), waiting 3, 6, 12, then 15 s between tries, until you
press Control-C. Control-] (or Control-C, or closing the window) ends the session and disconnects. Run without a terminal (from an
automation, say), it connects in the background instead.

| Command | What it does |
|---|---|
| `b20e-link` | connect and stay open as the keyboard window; ending it disconnects |
| `b20e-link start` | connect in the background and return; if that fails, keep retrying in the background until it connects |
| `b20e-link stop` | disconnect, and stop any background retrying |
| `b20e-link status` | this PC's side of the link, and any background retrying |
| `b20e-link keys` | which Mac app is blocking the keyboard, and how to free it |
| `b20e-link type` | only the keyboard window; leaves Deskflow as it is |
| `b20e-link update` | replace the Mac's copy with the one in `~/.local/share/deskflow-link/` on this PC (checks the download first and keeps the old copy if it looks wrong) |
| `b20e-link help` | the list of commands |

Connecting skips the work when this PC is already linked to the Mac. Connect again after the Mac wakes from sleep or
this PC reboots.

## "Application is blocking the keyboard"

That is macOS Secure Input: while one app holds it, no other program sees the keyboard, Deskflow included. It is a
security feature, so it cannot be bypassed. `b20e-link keys` names the app and says how to free it (it can also quit
the app, after asking), and `b20e-link` warns about it when connecting. Usual causes: a password field that has
focus; **Secure Keyboard Entry** in the Terminal or iTerm2 menu, which blocks whenever that window is in front; and
`loginwindow` keeping it after an unlock, cleared by locking the screen (Control-Command-Q) and unlocking again.

### Fallback: the keyboard window

When the blocking app cannot be closed, use the window of `b20e-link` (or `b20e-link type`, which leaves
Deskflow as it is) and keep it in front. Secure Input stops other programs from reading the keyboard, but the app in front still gets its keys, so the
terminal sends them over SSH and `deskflow-type` on this PC presses them with xdotool. The mouse keeps working
through Deskflow, since Secure Input only covers the keyboard. Control-] ends it.

Limits, because a terminal only sees characters, not keys:
- Command shortcuts stay on the Mac. Control, Shift-Tab, arrows, Home/End, Page Up/Down, Delete and F1-F12 work
  (some F-keys only with the fn key, and macOS may take Control-arrows for Spaces).
- Alt: turn on **Use Option as Meta key** (Terminal > Settings > Profiles > Keyboard); otherwise Option types
  characters like å.
- Each key is a quick press and release: fine for typing and shortcuts, not for holding keys in games.
- Characters outside this PC's keyboard layout (€, curly quotes, other scripts) are best effort: xdotool remaps a
  spare key for them, and some apps miss it. Plain ASCII is reliable.

## How it works

- `connect IP` starts `deskflow-core client` directly. Every 15 s it reads `/proc/net/tcp` (no programs started);
  about 45 s after the link is gone, the client stops and nothing is left running.
- The watcher does one TCP check of the Mac's last-known LAN IP every 5 s, in a forked shell (on a J3710, starting
  programs is the expensive part). Every 60 s it also tries the `.local` name, then the Mac's LAN address as listed by
  Tailscale (`tailscale debug netmap`, needs `sudo tailscale set --operator=$USER`; only the address on this PC's own
  subnet is used). Deskflow traffic always goes over the LAN, never through Tailscale, whose relays add lag.
- `b20e-link start`'s background retrying is kept light on the Mac: the wait grows from 5 s to 60 s, and while this PC
  is away each try is one TCP check of its SSH port (no login). It ends once the Mac's Deskflow server has a client
  (read from `netstat`, no network traffic). Its log is `$TMPDIR/b20e-link.<uid>.log`.
- It refuses to start next to the Deskflow window. `deskflow-link status` and `deskflow-link log` show what happened,
  including why it is not connecting.

## Tested

On the [B20E](../../tested/ervpes-b20e.md) with a MacBook Air (Deskflow over Wi-Fi), 2026-12-02: the watcher at boot,
every lookup path with a stand-in client, and its cost with the Mac absent (1.1 s CPU per minute before tuning).
`deskflow-type`: the key parser with tests, a run in a real terminal, and xdotool's ASCII and control key names against an xterm on the
B20E. **Not yet tested:** `b20e-link` on the Mac (its Secure Input check only with stand-ins), `b20e-link` (keyboard window) and `type`
end to end (the session's connect, retry and disconnect steps, and `start`'s background retrying, only with stand-ins), and `connect` ending by itself after the Mac sleeps.
