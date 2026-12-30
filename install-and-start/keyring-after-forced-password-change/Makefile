# needs gcc and libpam0g-dev
LIBDIR ?= /usr/lib/$(shell gcc -print-multiarch)/security
pam_new_keyring_password.so: pam_new_keyring_password.c
	gcc -Wall -Wno-unused-parameter -Werror -O2 -fPIC -shared -Wl,-z,relro,-z,now -o $@ $< -lpam
install: pam_new_keyring_password.so
	install -m 644 $< $(LIBDIR)/
	install -m 644 new-keyring-password.pamconfig /usr/share/pam-configs/new-keyring-password
	DEBIAN_FRONTEND=noninteractive pam-auth-update --package --enable new-keyring-password
uninstall:
	DEBIAN_FRONTEND=noninteractive pam-auth-update --package --remove new-keyring-password
	rm -f /usr/share/pam-configs/new-keyring-password $(LIBDIR)/pam_new_keyring_password.so
clean:
	rm -f pam_new_keyring_password.so
.PHONY: install uninstall clean
