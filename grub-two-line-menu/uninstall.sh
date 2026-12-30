#!/bin/bash
# Gives the start menu of Ubuntu back. Run with sudo.
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "Run with sudo."; exit 1; }
rm -f /etc/grub.d/09_two_line_menu /usr/local/sbin/start-first /etc/default/grub.d/90-two-line-menu.cfg /etc/default/grub.d/95-start-first.cfg
for f in 10_linux 10_linux_zfs 20_linux_xen 20_memtest86+ 30_os-prober 30_uefi-firmware; do
  p=/etc/grub.d/$f; [ -e "$p" ] || continue
  [ "$(dpkg-statoverride --list "$p")" != "root root 644 $p" ] || { dpkg-statoverride --remove "$p"; chmod 755 "$p"; }
done
update-grub
echo "Done. The menu is Ubuntu's own again."
