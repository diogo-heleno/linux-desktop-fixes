#!/bin/bash
# Puts the two-line menu in. Run with sudo. SECONDS_SHOWN=10 is how long the menu waits.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); S=${SECONDS_SHOWN:-10}
[ "$(id -u)" = 0 ] || { echo "Run with sudo."; exit 1; }
[[ $S =~ ^[0-9]+$ ]] || { echo "SECONDS_SHOWN must be a number"; exit 1; }
sh "$HERE/09_two_line_menu" --check          # no Windows where it should be: nothing is touched
[ -e /boot/grub/grub.cfg.before-two-line-menu ] || cp /boot/grub/grub.cfg /boot/grub/grub.cfg.before-two-line-menu
cat > /etc/default/grub.d/90-two-line-menu.cfg <<C
GRUB_TIMEOUT=$S
GRUB_TIMEOUT_STYLE=menu
GRUB_RECORDFAIL_TIMEOUT=$S
C
install -m 755 "$HERE/09_two_line_menu" /etc/grub.d/09_two_line_menu
install -m 755 "$HERE/start-first" /usr/local/sbin/start-first
# dpkg-statoverride and not chmod: an update of grub keeps them switched off
for f in 10_linux 10_linux_zfs 20_linux_xen 20_memtest86+ 30_os-prober 30_uefi-firmware; do
  p=/etc/grub.d/$f; [ -e "$p" ] || continue
  dpkg-statoverride --list "$p" > /dev/null || dpkg-statoverride --update --add root root 0644 "$p"
done
update-grub
grep -q "'two-line-windows'" /boot/grub/grub.cfg || { echo "Windows is NOT in the menu. Run uninstall.sh."; exit 1; }
echo "Done. The menu shows Ubuntu and Windows for $S seconds."
