# Gruvbox Cursors

A complete X11/Wayland (Xcursor) cursor theme in the [Gruvbox](https://github.com/morhetz/gruvbox) palette.

| Variant | Look |
|---|---|
| `Gruvbox-Cream` | cream body (`#ebdbb2`), near-black outline (`#1d2021`) |
| `Gruvbox-Charcoal` | charcoal body (`#282828`), cream outline plus a thin dark outer ring |

Accent colors by meaning: orange = move/drag, aqua = resize, red = forbidden,
green = copy, purple = alias/link, blue = help, yellow = busy/menu.

## Install
```
./install.sh                # current user
sudo ./install.sh --system  # all users
```
Then select the theme (see the hints printed by the installer), e.g. on GNOME:
`gsettings set org.gnome.desktop.interface cursor-theme 'Gruvbox-Cream'`

For Flatpak apps: `flatpak override --user --filesystem=~/.local/share/icons:ro --filesystem=~/.icons:ro`

## What's inside
* 40 drawn cursors, each in 24, 32, 48, 64 and 96 px (so it scales on HiDPI)
* animated `wait` and `progress` (12 frames)
* 97 aliases/symlinks: legacy X11 names, CSS cursor names, Qt/GTK names and
  the hashed names old Firefox/Chromium builds look up
* `preview.png` shows every cursor on dark and light backgrounds
* `generate.py` regenerates everything (`pip install pillow numpy`, then `python3 generate.py out/`);
  edit the `C` palette dict or `VARIANTS` to make your own colorway

## Palette
bg0_h `#1d2021` · bg0 `#282828` · bg2 `#504945` · fg `#ebdbb2` · red `#fb4934` · green `#b8bb26`
yellow `#fabd2f` · blue `#83a598` · purple `#d3869b` · aqua `#8ec07c` · orange `#fe8019`

MIT licensed.
