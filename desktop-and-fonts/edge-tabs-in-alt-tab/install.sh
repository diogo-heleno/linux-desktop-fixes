#!/bin/bash
# Installs the two halves and the small program between them, for all users. Run with sudo.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
UUID=edge-tabs-alt-tab@linux-desktop-fixes
NAME=io.github.linux_desktop_fixes.edge_tabs
[ "$(id -u)" = 0 ] || { echo "Run with sudo."; exit 1; }
for c in python3 glib-compile-schemas; do command -v "$c" >/dev/null || { echo "Missing: $c"; exit 1; }; done
python3 -c 'from gi.repository import Gio' 2>/dev/null || { echo "Missing: python3-gi"; exit 1; }

EXT=/usr/share/gnome-shell/extensions/$UUID
rm -rf "$EXT" /usr/local/share/edge-tabs-alt-tab
install -d -m 755 "$EXT/schemas" /usr/local/share/edge-tabs-alt-tab/extension /usr/local/lib/edge-tabs-alt-tab \
  /etc/opt/edge/native-messaging-hosts
install -m 644 "$HERE/gnome-shell/$UUID"/*.js "$HERE/gnome-shell/$UUID"/*.json "$HERE/gnome-shell/$UUID"/*.css "$EXT/"
install -m 644 "$HERE/gnome-shell/$UUID"/schemas/*.xml "$EXT/schemas/"
glib-compile-schemas "$EXT/schemas"
install -m 644 "$HERE"/extension/* /usr/local/share/edge-tabs-alt-tab/extension/
install -m 755 "$HERE/host/edge-tabs-host" /usr/local/lib/edge-tabs-alt-tab/
install -m 644 "$HERE/host/no-photo.txt" /usr/local/lib/edge-tabs-alt-tab/
install -m 644 "$HERE/host/$NAME.json" /etc/opt/edge/native-messaging-hosts/

cat <<TXT
Installed. Two more steps, as your own user:
  1. In Edge, open edge://extensions, turn on "Developer mode", click "Load unpacked" and pick
     /usr/local/share/edge-tabs-alt-tab/extension   (once in each Edge profile you use)
  2. Log out and back in, then run:  gnome-extensions enable $UUID
Before you use it, add your bank and other private sites to ~/.config/edge-tabs-alt-tab/no-photo.txt (see the README).
TXT
