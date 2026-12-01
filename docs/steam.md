# Steam on HD Graphics 405

## SD card library

Steam needs a filesystem with symlinks. On exFAT it fails with "Disk Write Error" (`while creating symlink` in the
log). Use ext4 labelled `SteamSD`. **Formatting erases the card; check the device name with `lsblk` first:**
`sudo mkfs.ext4 -L SteamSD /dev/sdX1`. Then make it yours and mount it at boot:

```
sudo ./setup apply steam-sd-mount
sudo chown "$USER": /mnt/steam-sd      # a newly formatted card only
```

Add `/mnt/steam-sd` in Steam, Settings, Storage. Games already on the card are found again.
`x-systemd.automount` is left out on purpose: it seemed to show the drive twice in Steam.

## Proton

The GPU offers Vulkan 1.2, and DXVK 2 and later need 1.3, so many Direct3D 10/11 games exit at launch. OpenGL 4.6
works. Make wined3d the default for Proton Experimental, after Steam has installed it (do not overwrite an existing
file):

```
d="$HOME/.local/share/Steam/steamapps/common/Proton - Experimental"
[ -e "$d/user_settings.py" ] || printf 'user_settings = {\n    "PROTON_USE_WINED3D": "1",\n}\n' > "$d/user_settings.py"
```

Per game, in the launch options: `PROTON_USE_WINED3D=0 %command%` turns it off. Delete the file to undo.

| Game | What was seen |
|---|---|
| Rivals of Aether (32-bit, D3D11) | Exits at once with DXVK; a window stays up with wined3d |
| Brawlhalla | Runs with wined3d, CPU-heavy. Proton 7.0 exited after about 20 s. Ran with Proton-Sarek10-29 |

Proton-Sarek is a third-party build (github.com/pythonlover02/Proton-Sarek), marked unsupported by its author; it goes
in `~/.local/share/Steam/compatibilitytools.d`. The CPU has no AVX, so choose baseline x86-64 builds. No frame rates
were measured.
