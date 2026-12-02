# wifi-bar-unassigned (`wifi-fix`)

**Symptom:** after some boots there is no `wlan0`; the log has `rtw_8821ce ... failed with error -12`. It looks like a
driver problem, but the BIOS gave the card no PCI addresses. Removing and rescanning the card lets Linux assign them.

`setup apply wifi-bar-unassigned` installs `/usr/local/bin/wifi-fix`, a **Fix Wi-Fi** menu entry, and:

- `wifi-fix.service`: at boot, before NetworkManager, fixes the missing PCI addresses. Does nothing on a healthy boot.
- `wifi-fix-check.timer`: 5 minutes after boot, checks that the router answers (ping, or ARP for routers that ignore
  ping; Ethernet counts too). If not, it resets the card and tries again after 5, 10, 20, then every 30 minutes, until
  it works. After about 35 minutes of failing it reboots, but only if the card itself looks at fault (it sees no
  networks, or sees yours and still cannot reach the router). If it sees other networks but not yours, the router is
  probably off and a reboot would not help, so it only keeps retrying. At most `max-reboots` automatic reboots in a
  row; the count resets once Wi-Fi works. Before rebooting it waits 2 minutes and shows a desktop notice.

```
wifi-fix status     # card, network, the boot check's last step, reboots in a row; changes nothing
wifi-fix config     # edit /etc/wifi-fix.conf, then shows the settings in effect
wifi-fix            # fix it if broken (asks for your password)
wifi-fix reset      # reset the card even if it looks healthy
journalctl -b -u wifi-fix -u wifi-fix-check
```

Settings in `/etc/wifi-fix.conf` (written with the defaults on the first check; a value that is not valid falls back
to its default). A change applies at the check's next round:

| Setting | Default | |
|---|---|---|
| `check` | `on` | the check 5 minutes after boot |
| `auto-reboot` | `on` | reboot when resets do not help and the card looks at fault |
| `max-reboots` | `2` | automatic reboots in a row (1-9); after that it only keeps resetting |

A reboot is a warm restart: if a bad boot only clears after the power is removed, it will not help. Then shut down,
unplug the power for 30 seconds, and boot again.

**Tested:** the remove/rescan by hand on a real bad boot; the boot fix on a healthy card (no-op) and `reset`. The check
with stand-ins for sysfs, `ip`, `ping`, `nmcli` and `systemctl`: OK at once, OK after a reset, router that ignores ping,
reboot when the card is at fault, no reboot when the router is off, with `auto-reboot=off`, or after `max-reboots`,
cancelling during the 2-minute warning, and Wi-Fi coming back during it.
**Not tested:** the boot fix and the check on a real bad boot, and a real automatic reboot. The trigger for bad boots is unknown.
