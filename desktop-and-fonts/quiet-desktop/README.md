# No error windows at login, no welcome tour, no sleep

**State: a recipe, in use on our own PCs (Ubuntu 26.04).**

Three small things that come back at every login or at the wrong moment.

## "Ubuntu has experienced an internal error"

Some programs crash when the PC is switched off with them open (Signal and Spotify, on ours). At the next login Ubuntu shows a window for each one. This stops the windows and the reports:

    echo 'enabled=0' | sudo tee /etc/default/apport
    sudo systemctl disable --now apport.service apport-autoreport.path apport-autoreport.timer

The crash is still in the journal: `journalctl -b -1 -p err`. **You lose the reports to Ubuntu**, which help them to correct things.

To undo: `echo 'enabled=1' | sudo tee /etc/default/apport`, and `sudo systemctl enable --now` with the same three names.

## The welcome tour

For all users, before their first login:

    sudo systemctl --global mask gnome-initial-setup-first-login.service gnome-initial-setup-upgrade-login.service

The usual advice, a file `~/.config/gnome-initial-setup-done`, does not stop the second one.

To undo: the same command with `unmask`.

## A PC that must stay on

For one that you reach from outside, or that others need. Turning sleep off in Settings only counts for the user who is logged in, not for the login screen:

    sudo systemctl mask sleep.target suspend.target hibernate.target hybrid-sleep.target

**Not for a laptop:** it goes on working with the lid closed, in the bag.

To undo: the same command with `unmask`.

## Tested

On our own PCs, and in a virtual machine with a clean Ubuntu: a restart with Signal and Spotify open, and then a login without windows.

## Not tested

Other versions of Ubuntu, where the names of the services may be others.
