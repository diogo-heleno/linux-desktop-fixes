# Runs the real xfreerdp and the real window manager of GNOME (mutter), with
# monitors that do not exist and a pretend RDP server. See ../README.md.
FROM ubuntu:26.04
RUN apt-get update -q && DEBIAN_FRONTEND=noninteractive apt-get install -y -q --no-install-recommends \
  freerdp3-x11 freerdp3-dev libwinpr3-dev libx11-dev gcc libc6-dev pkg-config \
  mutter xwayland x11-utils x11-xserver-utils xdotool wmctrl dbus libgl1-mesa-dri openssl python3
COPY fake-rail-server.c panel.c /src/
RUN cd /usr/local/bin \
  && gcc -o fake-rail-server /src/fake-rail-server.c $(pkg-config --cflags --libs freerdp-server3 freerdp3 winpr3) \
  && gcc -o panel /src/panel.c -lX11
