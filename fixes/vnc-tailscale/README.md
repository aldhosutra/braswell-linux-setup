# vnc-tailscale

See and control this PC's desktop from another computer on your Tailscale network. x11vnc listens on `localhost`
only; `tailscale serve` passes port 5900 to the tailnet and nowhere else, so nothing is open on the LAN.

```
curl -fsSL https://tailscale.com/install.sh | sh     # or the package from tailscale.com/download
sudo tailscale up                                     # log in; tailscaled starts at boot from then on
sudo tailscale set --operator=$USER                   # optional: lets deskflow-link read the tailnet without sudo
sudo apt install x11vnc
mkdir -p ~/.vnc && x11vnc -storepasswd ~/.vnc/passwd  # VNC password; keep it out of any repository
mkdir -p ~/.config/systemd/user && cp x11vnc.service ~/.config/systemd/user/
systemctl --user daemon-reload && systemctl --user enable --now x11vnc
sudo tailscale serve --bg --tcp 5900 tcp://localhost:5900
```

Connect from the other computer to `vnc://THIS-PC-TAILSCALE-NAME:5900` (on a Mac: Finder, Go, Connect to Server).
The service shares display `:0` once you are logged in, so set up automatic login if the PC has no keyboard. Undo:
`systemctl --user disable --now x11vnc`, `sudo tailscale serve reset`.

Tested on the [B20E](../../tested/ervpes-b20e.md) 2026-12-02: Tailscale and VNC came back by themselves after reboots.
