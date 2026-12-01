# wifi-bar-unassigned (`wifi-fix`)

**Symptom:** after some boots there is no `wlan0`; the log has `rtw_8821ce ... failed with error -12`. It looks like a
driver problem, but the BIOS gave the card no PCI addresses. Removing and rescanning the card lets Linux assign them.

`setup apply wifi-bar-unassigned` installs `/usr/local/bin/wifi-fix`, a **Fix Wi-Fi** menu entry, and
`wifi-fix.service`, which does nothing on a healthy boot.

```
wifi-fix --status     # read-only
wifi-fix              # fix it if broken (asks for your password)
wifi-fix --force      # reset the card even if it looks healthy
journalctl -b -u wifi-fix
```

**Tested:** the remove/rescan by hand on a real bad boot; the script on a healthy card (no-op) and with `--force`.
**Not tested:** the boot service on a real bad boot. The trigger for bad boots is unknown.

If it keeps failing, shut down and unplug the power for 30 seconds.
