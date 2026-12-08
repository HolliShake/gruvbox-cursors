#!/usr/bin/env bash
# Install Gruvbox cursor themes.
#   ./install.sh            -> per-user  (~/.local/share/icons and ~/.icons)
#   sudo ./install.sh --system -> system-wide (/usr/share/icons)
set -e
cd "$(dirname "$0")"
if [ "$1" = "--system" ]; then
  DEST=/usr/share/icons
  mkdir -p "$DEST"
else
  DEST="$HOME/.local/share/icons"
  mkdir -p "$DEST" "$HOME/.icons"
fi
for t in Gruvbox-Cream Gruvbox-Charcoal; do
  rm -rf "$DEST/$t"
  cp -a "$t" "$DEST/$t"
  [ "$1" = "--system" ] || { rm -rf "$HOME/.icons/$t"; ln -s "$DEST/$t" "$HOME/.icons/$t"; }
  echo "installed $t -> $DEST/$t"
done
echo
echo "Activate (pick one):"
echo "  GNOME : gsettings set org.gnome.desktop.interface cursor-theme 'Gruvbox-Cream'"
echo "  KDE   : System Settings > Appearance > Cursors"
echo "  Sway  : seat seat0 xcursor_theme Gruvbox-Cream 32"
echo "  Hypr  : hyprctl setcursor Gruvbox-Cream 32   (and env = XCURSOR_THEME,Gruvbox-Cream)"
echo "  X11   : add 'Xcursor.theme: Gruvbox-Cream' to ~/.Xresources"
