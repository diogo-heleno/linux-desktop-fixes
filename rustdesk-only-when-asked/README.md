# RustDesk installed, but not waiting for connections all day

**State: a recipe. The first step is in use on our own PCs. The second one comes from reading the code of RustDesk 1.5.5 and was NOT run.**

## Problem

You install [RustDesk](https://rustdesk.com/) to help somebody else, or to be helped once in a while. The package also starts a service, now and at every start of the PC, which waits for connections to **your** PC with nobody looking.

## How to apply

**1. Now.** Turn the service off. You can still connect to others.

    sudo systemctl disable --now rustdesk
    systemctl is-active rustdesk; systemctl is-enabled rustdesk

It has to answer `inactive` and `disabled`.

**2. After the next update.** The package turns the service on again each time it is installed or updated (its `postinst` runs `systemctl enable` and `systemctl start`). It also deletes a `mask`. A condition in a folder of its own is not touched by it:

    sudo install -d /etc/systemd/system/rustdesk.service.d
    printf '[Unit]\nConditionPathExists=/etc/rustdesk-allowed\n' | sudo tee /etc/systemd/system/rustdesk.service.d/only-when-asked.conf
    sudo systemctl daemon-reload

Without the file `/etc/rustdesk-allowed` the service does not start, whoever asks for it. **After an update, look again** with the two commands above; `inactive` is the one that counts.

## With the window open

**This does not close the door while the window of RustDesk is open.** When it finds no service, the window starts one of its own, and your PC can be reached with its number and password until you close it. That is what you want when somebody helps you. When you only want to help others, open it with `rustdesk --no-server`, which starts none. Or close the window at the end, and look in Settings, Security, at who may connect and how.

## How to let connections in again

    sudo touch /etc/rustdesk-allowed
    sudo systemctl enable --now rustdesk

## How to undo

    sudo rm -r /etc/systemd/system/rustdesk.service.d
    sudo rm -f /etc/rustdesk-allowed
    sudo systemctl daemon-reload
    sudo systemctl enable --now rustdesk

## Tested

Step 1, on our own PCs with Ubuntu 26.04 and the package from the releases page of RustDesk.

## Not tested

- Step 2, with a real update.
- What the window accepts while it is open, and `--no-server`: we read it in the code (`core_main.rs` and `server.rs`), we did not try it.
- RustDesk from Flatpak, which has no such service.
