# vnc-tailscale

See and control this PC's desktop from another computer on your Tailscale network. x11vnc listens on `localhost`
only; `tailscale serve` passes port 5900 to the tailnet and nowhere else, so nothing is open on the LAN.

```
curl -fsSL https://tailscale.com/install.sh | sh     # or the package from tailscale.com/download
sudo tailscale up                                     # log in; tailscaled starts at boot from then on
sudo tailscale set --operator=$USER                   # optional: lets deskflow-link read the tailnet without sudo
sudo apt install x11vnc
mkdir -p ~/.vnc && x11vnc -storepasswd ~/.vnc/passwd  # VNC password; keep it out of any repository
mkdir -p ~/.local/bin && cp vnc-screen-size ~/.local/bin/
mkdir -p ~/.config/systemd/user && cp x11vnc.service ~/.config/systemd/user/
systemctl --user daemon-reload && systemctl --user enable --now x11vnc
sudo tailscale serve --bg --tcp 5900 tcp://localhost:5900
```

Connect from the other computer to `vnc://THIS-PC-TAILSCALE-NAME:5900` (on a Mac: Finder, Go, Connect to Server).
The service shares display `:0` once you are logged in, so set up automatic login if the PC has no keyboard. Undo:
`systemctl --user disable --now x11vnc`, `sudo tailscale serve reset`, and delete `~/.local/bin/vnc-screen-size` and
`~/.config/vnc-screen-size.conf`.

## Screen size with the TV off

VNC shows the same desktop as the TV, so both have the same resolution. But if the TV is off when the PC starts, X finds
no screen and falls back to 1024x768 until the TV comes on. `vnc-screen-size` runs before x11vnc and sets a better size
in that case. With a screen connected it does nothing.

Choose the size in `~/.config/vnc-screen-size.conf` (written with the default on the first start):

| `size=` | With the TV off at startup |
|---|---|
| `tv` (default) | the TV's resolution saved in Xfce's display settings, or 1280x720 if there is none |
| `1600x900` | that size; anything from 640x480 to 3840x2160 |
| `off` | leave it alone (1024x768) |

A value that is not valid counts as `tv`. Apply a change with `systemctl --user restart x11vnc`, which disconnects VNC
for a moment; `off` takes effect at the next reboot. When the TV comes on, Xfce sets the TV's own resolution again.
`journalctl --user -b -u x11vnc | grep -E 'screen connected|size='` shows what it did.

Tested on the [B20E](../../tested/ervpes-b20e.md) 2026-12-02: Tailscale and VNC came back by themselves after reboots.
`vnc-screen-size`
(2026-12-14) was tested with stand-ins and on an Xorg with the dummy driver and no active output, and on the B20E with
the TV connected (no-op). **Not tested:** a real start with the TV off.
