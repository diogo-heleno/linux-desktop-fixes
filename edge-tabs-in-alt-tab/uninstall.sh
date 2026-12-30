#!/bin/bash
# Removes what install.sh put there. Run with sudo.
set -euo pipefail
UUID=edge-tabs-alt-tab@linux-desktop-fixes
[ "$(id -u)" = 0 ] || { echo "Run with sudo."; exit 1; }
U=${SUDO_USER:-}
if [ -n "$U" ]; then
  # switches it off in the running session; without one there is nothing to switch off
  runuser -u "$U" -- env DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$(id -u "$U")/bus" gnome-extensions disable "$UUID" \
    || echo "(no session to switch it off in)"
fi
rm -rf "/usr/share/gnome-shell/extensions/$UUID" /usr/local/share/edge-tabs-alt-tab /usr/local/lib/edge-tabs-alt-tab
rm -f /etc/opt/edge/native-messaging-hosts/io.github.linux_desktop_fixes.edge_tabs.json
echo "Your own list of sites, if you made one, is still in ~/.config/edge-tabs-alt-tab: delete that folder too."
echo "Removed. Now remove \"Edge tabs in Alt+Tab\" in edge://extensions, then log out and back in."
