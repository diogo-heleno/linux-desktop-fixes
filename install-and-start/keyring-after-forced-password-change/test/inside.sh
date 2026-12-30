# Runs inside the container, from run.sh. The passwords are invented.
userdel -r ubuntu 2>/dev/null; useradd -m -s /bin/bash -u 1000 tester; echo 'tester:temporary-1' | chpasswd; chage -d 0 tester
mkdir -p /run/user/1000; chown tester: /run/user/1000
if [ "$1" != without ]; then cp -r /fix /build; cd /build && make -s install >/tmp/make 2>&1 || { cat /tmp/make; exit 9; }; fi
if [ "$1" = removed ]; then
  make -s uninstall >/dev/null 2>&1
  if grep -rq pam_new_keyring_password /etc/pam.d /usr/share/pam-configs || ls /usr/lib/*/security/pam_new_keyring_password.so >/dev/null 2>&1; then echo "something was left"; else echo clean; fi
  exit
fi
if [ "${2:-}" = existing ]; then install -d -o tester /home/tester/.local /home/tester/.local/share /home/tester/.local/share/keyrings; echo mine > /home/tester/.local/share/keyrings/login.keyring; fi
sed -i '/pam_loginuid\|pam_selinux\|pam_keyinit/d' /etc/pam.d/gdm-password     # these three need a real machine, not the safe
# what pam_systemd does in the real one: the session, and only the session, has a place for the service
echo 'XDG_RUNTIME_DIR=/run/user/1000' > /xdg; sed -i '/^session.*pam_gnome_keyring/i session optional pam_env.so readenv=1 envfile=/xdg' /etc/pam.d/gdm-password
cat > /e.exp <<'X'
set timeout 20
spawn pamtester gdm-password tester authenticate "chauthtok(PAM_CHANGE_EXPIRED_AUTHTOK)" open_session
expect -nocase "password:"; send "temporary-1\r"
expect -nocase "current password:"; send "temporary-1\r"
expect -nocase "new password:"; send "Chosen-2 x\r"
expect -nocase "new password:"; send "Chosen-2 x\r"
expect eof
X
expect /e.exp > /out 2>&1
# what the session's own service does right after: the running one takes the desktop's bus and writes the safe
runuser -u tester -- env HOME=/home/tester XDG_RUNTIME_DIR=/run/user/1000 dbus-run-session -- sh -c 'gnome-keyring-daemon --start --components=secrets; sleep 1' >> /out 2>&1; pkill -f [g]nome-keyring-daemon; sleep 0.5
grep -q "successfully opened" /out || { cat /out; exit 9; }
K=/home/tester/.local/share/keyrings/login.keyring
[ "${2:-}" = existing ] && { cat $K; exit; }
[ -s $K ] || { cat /out; echo "the safe was not made at the first login: nothing was measured"; exit 9; }
opens(){ rm -rf /run/user/1000/keyring; printf %s "$1" | runuser -u tester -- env HOME=/home/tester XDG_RUNTIME_DIR=/run/user/1000 dbus-run-session -- bash -c 'gnome-keyring-daemon --unlock --components=secrets >/dev/null 2>&1; sleep 1; gdbus call --session -d org.freedesktop.secrets -o /org/freedesktop/secrets/collection/login -m org.freedesktop.DBus.Properties.Get org.freedesktop.Secret.Collection Locked; pkill -u tester -x gnome-keyring-d' | grep -q '<false>' && echo opens || echo "does not open"; }
echo "new: $(opens 'Chosen-2 x')"; echo "old: $(opens temporary-1)"
grep -rlaF -e 'Chosen-2 x' /home /run /var /etc /tmp 2>/dev/null | sed 's/^/WRITTEN IN CLEAR: /'
