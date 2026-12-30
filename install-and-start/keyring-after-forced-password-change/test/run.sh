#!/bin/bash
# The password safe after a forced change of password: Ubuntu 26.04's own gdm-password rules, gnome-keyring and this module, in a
# container. It also runs WITHOUT the module and expects to see the problem there: otherwise this test would measure nothing.
set -euo pipefail
HERE=$(cd "$(dirname "$0")/.." && pwd)
docker build -q -t new-keyring-test - >/dev/null <<'D'
FROM ubuntu:26.04
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends gdm3 pamtester libpam-gnome-keyring \
  gnome-keyring dbus dbus-bin libglib2.0-bin expect gcc make libc6-dev libpam0g-dev && rm -rf /var/lib/apt/lists/*
D
case_(){ docker run --rm -i --network none -v "$HERE:/fix:ro" new-keyring-test bash -s "$@" < "$HERE/test/inside.sh"; }
want(){ if [ "$2" = "$3" ]; then echo "ok     $1"; else echo "FAIL   $1: $2"; exit 1; fi; }
want "with the module: the new password opens the safe" "$(case_ with | tr '\n' ' ')" "new: opens old: does not open "
want "without it: only the old one does" "$(case_ without | tr '\n' ' ')" "new: does not open old: opens "
want "a safe that already exists is not touched" "$(case_ with existing)" "mine"
want "make uninstall leaves nothing behind" "$(case_ removed)" "clean"
