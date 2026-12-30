# A real GNOME Shell 50 (headless). Nothing is installed on the host.
FROM ubuntu:26.04
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends gnome-shell python3-gi \
  python3 python3-dbusmock dbus dbus-user-session libglib2.0-bin adwaita-icon-theme fonts-ubuntu libgl1-mesa-dri \
  gir1.2-gdkpixbuf-2.0 procps && rm -rf /var/lib/apt/lists/*
RUN userdel -r ubuntu 2>/dev/null; useradd -m -u 1000 tester
