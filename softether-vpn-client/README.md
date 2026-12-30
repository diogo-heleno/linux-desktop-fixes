# SoftEther VPN on Ubuntu: only for the company network, and back by itself

**State: a recipe, in use on our own PCs. The reconnection was done by hand and worked; the automatic one is installed but we have not seen it act yet.**

## Problems

1. The VPN client of SoftEther has no window on Linux, and an account exported from Windows is refused.
2. When it connects, it may take all your internet traffic through the company.
3. **It can say "Connected" and carry nothing.** On one of our PCs that lasted 31 hours.

## How to apply

    sudo apt install softether-vpnclient softether-vpncmd
    sudo systemctl enable --now softether-vpnclient
    vpncmd localhost /CLIENT /CMD NicCreate work

**The account.** Export it on Windows ("Export VPN Connection Setting"). The file has the name of the Windows network card in it, which does not exist here. Change it, and import the file:

    cd ~/Downloads
    sed -i -E 's/^(\s*string DeviceName).*/\1 work/; s/^(\s*string AccountName).*/\1 Work/' account.vpn
    vpncmd localhost /CLIENT /CMD AccountImport account.vpn
    vpncmd localhost /CLIENT /CMD AccountStartupSet Work
    vpncmd localhost /CLIENT /CMD AccountConnect Work

`vpncmd` takes everything that starts with `/` for an option, so a full path fails. That is why the first line is `cd`. The file holds your password in a form that opens the VPN: delete it afterwards.

**The address, without the internet traffic.** The card is called `vpn_work`. Copy [`50-vpn.network`](50-vpn.network) to `/etc/systemd/network/` and [`50-vpn.conf`](50-vpn.conf) to `/etc/NetworkManager/conf.d/`: systemd-networkd takes care of this card only, asks for an address, and takes no route and no name server from there. NetworkManager keeps the rest.

    sudo systemctl mask systemd-networkd-wait-online.service
    sudo systemctl enable --now systemd-networkd
    sudo systemctl reload NetworkManager

Without the first line, the start of the PC waits for the VPN. Check with `ip route show default`: `vpn_work` must not be there.

## Connected, and nothing passes

The PC lost its address on the VPN and the server did not answer the requests for a new one. This brought it back. `networkctl reconfigure` alone did not.

    vpncmd localhost /CLIENT /CMD AccountDisconnect Work
    vpncmd localhost /CLIENT /CMD AccountConnect Work
    sudo networkctl renew vpn_work

If you make a timer that does it for you, these rules kept ours quiet:

- Do not believe the word "Connected". Ask something on the other side to answer.
- Act only after 15 minutes without an answer, seen three times. Start the count again after the PC wakes up.
- Without internet, or without the VPN server, do nothing. A probe that fails is not a VPN that is down.
- Four attempts, after 10, 20 and 40 minutes, then one single notice on the screen.

## How to undo

    vpncmd localhost /CLIENT /CMD AccountDisconnect Work
    vpncmd localhost /CLIENT /CMD AccountDelete Work
    vpncmd localhost /CLIENT /CMD NicDelete work
    sudo rm /etc/systemd/network/50-vpn.network /etc/NetworkManager/conf.d/50-vpn.conf
    sudo systemctl unmask systemd-networkd-wait-online.service
    sudo apt remove softether-vpnclient softether-vpncmd

## Tested

On our own PCs with Ubuntu 26.04 and a company SoftEther server, and in a virtual machine with a server of our own.

## Not tested

- The commands with these example names.
- Networks that need a name server of the company: this recipe does not take one.
