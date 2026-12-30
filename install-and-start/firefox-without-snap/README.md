# Firefox from Mozilla in place of the snap, on Ubuntu

**State: a recipe, in use on our own PCs (Ubuntu 26.04).**

## Problem

On Ubuntu, `apt install firefox` installs the snap. Adding the repository of Mozilla is not enough: you go on with the snap, or end up without Firefox.

## Cause

The Ubuntu package called `firefox` only fetches the snap, and **its version number (`1:1snap1`) is higher than any of Mozilla's**. So apt thinks it is the newer one.

## How to apply

Get the key, and check that the fingerprint is `35BA A0B3 3E9E B396 F59C A838 C0BA 5CE6 DC63 15A3`, which Mozilla publishes on its [page for Linux](https://support.mozilla.org/en-US/kb/install-firefox-linux):

    sudo install -d -m 755 /etc/apt/keyrings
    curl -fsSL https://packages.mozilla.org/apt/repo-signing-key.gpg | sudo tee /etc/apt/keyrings/mozilla.asc > /dev/null
    gpg --show-keys --with-fingerprint /etc/apt/keyrings/mozilla.asc

**If you already use the snap, copy your profile before the next step.** Your bookmarks and passwords are inside the snap, and `snap remove` takes them away. Close Firefox, then:

    mkdir -p ~/.mozilla
    cp -a ~/snap/firefox/common/.mozilla/firefox ~/.mozilla/

Look into `~/.mozilla/firefox` before you go on. Firefox Sync is the other way.

Copy the two files, and swap one for the other:

    sudo cp mozilla.sources /etc/apt/sources.list.d/
    sudo cp mozilla.pref /etc/apt/preferences.d/mozilla
    sudo snap remove firefox
    sudo apt update
    sudo apt install --allow-downgrades firefox

A higher priority ([`mozilla.pref`](mozilla.pref)) is what makes apt accept the "older" one, now and in later updates. For another language: `sudo apt install firefox-l10n-pt-pt`, for example.

If the new Firefox opens empty, choose your old profile in `about:profiles`.

## How to undo

The snap starts with an empty profile. Yours stays in `~/.mozilla/firefox`.

    sudo rm /etc/apt/sources.list.d/mozilla.sources /etc/apt/preferences.d/mozilla
    sudo apt update
    sudo apt remove firefox
    sudo snap install firefox

## Tested

On new installs of Ubuntu 26.04, in a virtual machine and on real PCs. It stays with Mozilla's version after system updates.

## Not tested

- Moving a profile from the snap, with the commands above: our PCs were new.
