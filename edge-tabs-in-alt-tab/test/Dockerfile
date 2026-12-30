# A real GNOME Shell 50 (headless) and the real Microsoft Edge. Nothing is installed on the host.
FROM ubuntu:26.04
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends gnome-shell gjs nodejs python3-gi \
  python3 python3-dbusmock gir1.2-gtk-4.0 dbus dbus-user-session libglib2.0-bin adwaita-icon-theme yaru-theme-icon \
  fonts-ubuntu libgl1-mesa-dri curl ca-certificates gpg procps && rm -rf /var/lib/apt/lists/*
RUN curl -fsSL https://packages.microsoft.com/keys/microsoft.asc | gpg --dearmor -o /usr/share/keyrings/microsoft.gpg \
  && echo 'deb [arch=amd64 signed-by=/usr/share/keyrings/microsoft.gpg] https://packages.microsoft.com/repos/edge stable main' > /etc/apt/sources.list.d/edge.list \
  && apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends microsoft-edge-stable && rm -rf /var/lib/apt/lists/*
RUN userdel -r ubuntu 2>/dev/null; useradd -m -u 1000 tester
