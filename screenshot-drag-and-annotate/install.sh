#!/bin/bash
# Installs the extension and the small program that opens Satty, for all users. Run with sudo.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
UUID=snip-and-annotate@linux-desktop-fixes
EXT=/usr/share/gnome-shell/extensions/$UUID
[ "$(id -u)" = 0 ] || { echo "Run with sudo."; exit 1; }
command -v glib-compile-schemas >/dev/null || { echo "Missing: glib-compile-schemas"; exit 1; }
install -d -m 755 "$EXT/schemas" /etc/xdg/satty
install -m 644 "$HERE/$UUID"/extension.js "$HERE/$UUID"/metadata.json "$EXT/"
install -m 644 "$HERE/$UUID"/schemas/*.xml "$EXT/schemas/"
glib-compile-schemas "$EXT/schemas"
install -m 755 "$HERE/annotate-picture" /usr/local/bin/annotate-picture
if [ -e /etc/xdg/satty/config.toml ]; then echo "kept your /etc/xdg/satty/config.toml"; else install -m 644 "$HERE/satty.toml" /etc/xdg/satty/config.toml; fi
command -v satty >/dev/null || echo "Satty is not installed: the capture works, the arrows and the text do not. See the README."
echo "Installed. Log out and back in, then run:  gnome-extensions enable $UUID"
