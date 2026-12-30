#!/bin/bash
# Installs, uses and removes the extension in a container. Use: test/run.sh [folder for the logs]
set -euo pipefail
HERE=$(cd "$(dirname "$0")/.." && pwd)
OUT=$(mkdir -p "${1:-/tmp/snip-test}" && cd "${1:-/tmp/snip-test}" && pwd)
chmod 777 "$OUT"
docker build -q -t snip-test "$HERE/test" >/dev/null
docker run --rm --memory=3g --shm-size=512m -v "$HERE:/fix:ro" -v "$OUT:/out" snip-test bash -c '
    set -e
    mkdir -p /run/dbus && dbus-daemon --system --fork
    python3 -m dbusmock --system --template logind >/out/logind.log 2>&1 &     # GNOME Shell does not start without one
    /fix/install.sh >/out/install.log
    # in place of Satty: it only writes down what it was asked to open
    printf "#!/bin/sh\nprintf \"%%s\\n\" \"\$@\" > /tmp/satty-asked\n" > /usr/local/bin/satty; chmod +x /usr/local/bin/satty
    install -d -m 700 -o tester -g tester /run/user/1000
    setpriv --reuid=1000 --regid=1000 --init-groups env HOME=/home/tester XDG_RUNTIME_DIR=/run/user/1000 LANG=C.UTF-8 \
      PYTHONDONTWRITEBYTECODE=1 dbus-run-session python3 /fix/test/check.py
    /fix/uninstall.sh
    for f in /usr/share/gnome-shell/extensions/snip-and-annotate@linux-desktop-fixes /usr/local/bin/annotate-picture /etc/xdg/satty/config.toml; do
      [ ! -e "$f" ] || { echo "FAIL   uninstall left $f"; exit 1; }
    done
    echo "ok     uninstall leaves nothing behind"'
