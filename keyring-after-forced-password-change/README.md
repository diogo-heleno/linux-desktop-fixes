# The keyring asks for the old password for ever after a forced change at the first login

**State: tested in a container with the real programs of Ubuntu 26.04, with and without the module, and in a virtual machine. Not reported to GNOME yet, as far as we know.**

## Problem

You set up a PC for somebody with a temporary password that has to be changed at the first login (`chage -d 0 name`). They choose a new one, and it works. But from then on, at every start, a window asks for the password of the "login keyring", and the new one is refused. It wants the **temporary** one.

## Cause

The keyring is made during that first login. The login screen changes the password **before** the session exists. At that moment `pam_gnome_keyring` (50.0) cannot find its service, gives up, and goes on holding the old password. One second later the session uses that one to make the keyring.

## What this does

A very small PAM module (30 lines of C) that hands the new password to `pam_gnome_keyring`, in the memory of the login process. It writes nothing and logs nothing. It acts only while there is no keyring yet: an existing one is never touched.

**It handles a password during login.** Read [the code](pam_new_keyring_password.c) before you use it.

## How to apply

Before the first login of the new user:

    sudo apt install gcc make libpam0g-dev
    make
    sudo make install

## If it is too late

If the keyring already exists and you still know the temporary password: open "Passwords and Keys" (Seahorse), right-click the Login keyring, "Change Password".

If nothing is stored in it yet, moving the file away is simpler. A new one is made at the next login:

    mv ~/.local/share/keyrings/login.keyring ~/login.keyring.old

## How to undo

    sudo make uninstall

After the first login it has nothing more to do, so you can remove it.

## Tested

`test/run.sh` (Docker) uses the real login rules of the GNOME login screen and the real keyring:

- with the module the new password opens the keyring and the temporary one does not;
- **without it the opposite happens**, so the test does see the problem;
- a keyring that already exists stays the same;
- the new password is not written in clear anywhere;
- `make uninstall` leaves nothing behind.

In a virtual machine with a clean Ubuntu, with the whole first login by keyboard, the private version worked too.

## Not tested

- Other distributions, other versions of gnome-keyring, and KDE.
- Encrypted home folders and accounts from a company directory.
