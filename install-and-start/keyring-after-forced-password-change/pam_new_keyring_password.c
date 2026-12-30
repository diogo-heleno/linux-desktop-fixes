/* The password safe (login keyring) of a new account is born with the password its owner chooses, not with the temporary one.
 * When the login screen asks to change an expired password, the session does not exist yet. pam_gnome_keyring (50.0) then cannot
 * find its service (change_keyring_password returns before saying the service is missing), gives up, and goes on holding the OLD
 * password, which the session uses a second later to create the safe. This hands it the new one, under the name it reads:
 * "gkr_system_authtok". Memory of the login process only: nothing is written, nothing is logged. Only while there is no safe yet. */
#include <pwd.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <security/pam_modules.h>
#include <security/pam_ext.h>

static void wipe(pam_handle_t *ph, void *d, int e) { if (d) { explicit_bzero(d, strlen(d)); free(d); } }

int pam_sm_chauthtok(pam_handle_t *ph, int flags, int argc, const char **argv)
{
	const char *user = NULL, *new = NULL;
	char f[4096], *d;
	struct passwd *p;

	if (!(flags & PAM_UPDATE_AUTHTOK)) return PAM_IGNORE;
	if (pam_get_user(ph, &user, NULL) != PAM_SUCCESS || !user || !(p = getpwnam(user)) || p->pw_uid < 1000) return PAM_IGNORE;
	if (snprintf(f, sizeof f, "%s/.local/share/keyrings/login.keyring", p->pw_dir) >= (int)sizeof f || access(f, F_OK) == 0) return PAM_IGNORE;
	if (pam_get_item(ph, PAM_AUTHTOK, (const void **)&new) != PAM_SUCCESS || !new || !(d = strdup(new))) return PAM_IGNORE;
	if (pam_set_data(ph, "gkr_system_authtok", d, wipe) != PAM_SUCCESS) wipe(ph, d, 0);
	return PAM_IGNORE;
}
