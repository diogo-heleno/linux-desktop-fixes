#!/bin/bash
# Installs, uses and removes the fix in a container. Use: test/run.sh [folder for the screenshot and the logs]
set -euo pipefail
HERE=$(cd "$(dirname "$0")/.." && pwd)
OUT=$(mkdir -p "${1:-/tmp/edge-tabs-test}" && cd "${1:-/tmp/edge-tabs-test}" && pwd)
chmod 777 "$OUT"
docker build -q -t edge-tabs-test "$HERE/test" >/dev/null
docker run --rm -e PYTHONDONTWRITEBYTECODE=1 -v "$HERE:/fix:ro" edge-tabs-test sh -c 'gjs -m /fix/test/test_order.js &&
  node /fix/test/test_excluded.js && python3 /fix/test/test_no_photo.py'
docker run --rm --memory=5g --shm-size=1g -v "$HERE:/fix:ro" -v "$OUT:/out" edge-tabs-test bash -c '
    set -e
    mkdir -p /run/dbus && dbus-daemon --system --fork
    python3 -m dbusmock --system --template logind >/out/logind.log 2>&1 &     # GNOME Shell does not start without one
    /fix/install.sh >/out/install.log
    chown -R tester /usr/local/share/edge-tabs-alt-tab/extension      # the test puts a counter in front of the Edge script
    install -d -m 700 -o tester -g tester /run/user/1000
    as_user="setpriv --reuid=1000 --regid=1000 --init-groups env HOME=/home/tester XDG_RUNTIME_DIR=/run/user/1000 LANG=C.UTF-8 PYTHONDONTWRITEBYTECODE=1"
    $as_user dbus-run-session python3 /fix/test/check.py
    /fix/uninstall.sh
    for f in /usr/share/gnome-shell/extensions/edge-tabs-alt-tab@linux-desktop-fixes /usr/local/share/edge-tabs-alt-tab \
      /usr/local/lib/edge-tabs-alt-tab /etc/opt/edge/native-messaging-hosts/io.github.linux_desktop_fixes.edge_tabs.json; do
      [ ! -e "$f" ] || { echo "FAIL   uninstall left $f"; exit 1; }
    done
    echo "ok     uninstall leaves nothing behind"'
