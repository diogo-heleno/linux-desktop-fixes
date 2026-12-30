#!/bin/bash
# Removes what install.sh put there. Satty itself stays. Run with sudo.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
[ "$(id -u)" = 0 ] || { echo "Run with sudo."; exit 1; }
rm -rf /usr/share/gnome-shell/extensions/snip-and-annotate@linux-desktop-fixes
rm -f /usr/local/bin/annotate-picture
if cmp -s "$HERE/satty.toml" /etc/xdg/satty/config.toml; then rm -f /etc/xdg/satty/config.toml; fi
echo "Removed. Log out and back in."
