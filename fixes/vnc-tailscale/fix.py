"""Report only: remote access is a personal choice and needs a Tailscale account."""
import common as c


def check():
    return "manual", "optional: reach this desktop over VNC through Tailscale; see fixes/vnc-tailscale/README.md"


def apply():
    raise c.Refuse("run the steps in fixes/vnc-tailscale/README.md yourself")


def undo():
    raise c.Refuse("run 'systemctl --user disable --now x11vnc' and 'sudo tailscale serve reset'")
