# SoftEther VPN on Ubuntu: only for the company network, and back by itself

**State: a recipe, in use on our own PCs. The reconnection was done by hand and worked. A private version of the watchdog is installed on them, but we have not seen it act yet; the copy here only ran in its test.**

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

    systemctl is-enabled systemd-networkd        # write down the answer: you need it to undo
    sudo systemctl mask systemd-networkd-wait-online.service
    sudo systemctl enable --now systemd-networkd
    sudo systemctl reload NetworkManager

Without the `mask`, the start of the PC waits for the VPN. Check with `ip route show default`: `vpn_work` must not be there.

## Connected, and nothing passes

The PC lost its address on the VPN and the server did not answer the requests for a new one. This brought it back. `networkctl reconfigure` alone did not.

    vpncmd localhost /CLIENT /CMD AccountDisconnect Work
    vpncmd localhost /CLIENT /CMD AccountConnect Work
    sudo networkctl renew vpn_work

### By itself

[`vpn-watchdog`](vpn-watchdog) does this for you, every 3 minutes. Write your own values in a copy of [`vpn-watchdog.example.json`](vpn-watchdog.example.json):

- `interface`, `account` and `server`: the card, the name of the account in SoftEther, and the address and port of the VPN server on the internet;
- `ping` and `ports`: at least two things to ask on the other side. **They must only be reachable over the VPN**, and answer when it is well;
- `notify`: your user name, for the notice on the screen. Leave it empty for none.

Then:

    sudo install -m 755 vpn-watchdog /usr/local/sbin/
    sudo install -m 644 my-vpn-watchdog.json /etc/vpn-watchdog.json
    sudo vpn-watchdog --dry-run

The last line only measures. With the VPN well it has to end in "would do: nothing". Only then:

    sudo cp vpn-watchdog.service vpn-watchdog.timer /etc/systemd/system/
    sudo systemctl daemon-reload
    sudo systemctl enable --now vpn-watchdog.timer

What it does is in `journalctl -u vpn-watchdog`. **It does not tell you when it is dead itself:** `sudo vpn-watchdog --status` does, and ends with 1 if it stopped or gave up. To leave the VPN off on purpose, first `sudo systemctl stop vpn-watchdog.timer`.

Its rules, which also serve for another VPN:

- Do not believe the word "Connected". Ask something on the other side to answer.
- Act only after 15 minutes without an answer, seen three times. Start the count again after the PC wakes up.
- Without internet, or without the VPN server, do nothing. A probe that fails is not a VPN that is down.
- Four attempts, after 10, 20 and 40 minutes, then one single notice on the screen. The attempts count from zero again after 30 good minutes, or a restart.

## How to undo

The watchdog first, if you installed it, or it connects the VPN again:

    sudo systemctl disable --now vpn-watchdog.timer
    sudo rm /etc/systemd/system/vpn-watchdog.timer /etc/systemd/system/vpn-watchdog.service
    sudo rm -r /usr/local/sbin/vpn-watchdog /etc/vpn-watchdog.json /var/lib/vpn-watchdog
    sudo systemctl daemon-reload

Then the VPN:

    vpncmd localhost /CLIENT /CMD AccountDisconnect Work
    vpncmd localhost /CLIENT /CMD AccountDelete Work
    vpncmd localhost /CLIENT /CMD NicDelete work
    sudo rm /etc/systemd/network/50-vpn.network /etc/NetworkManager/conf.d/50-vpn.conf
    sudo systemctl unmask systemd-networkd-wait-online.service
    sudo systemctl reload NetworkManager
    sudo apt remove softether-vpnclient softether-vpncmd

If `systemd-networkd` was off before (the answer you wrote down was `disabled`), turn it off again:

    sudo systemctl disable --now systemd-networkd

## Tested

On our own PCs with Ubuntu 26.04 and a company SoftEther server, and in a virtual machine with a server of our own.

The watchdog: `python3 test/test_watchdog.py`, with every command, the network and the clocks as fakes. A good VPN left alone, no address, an address but no data, no internet, waking up, probes that fail, the four attempts, a restart.

## Not tested

- The commands with these example names.
- This copy of the watchdog with a real VPN. No version of it has met a real failure yet.
- Networks that need a name server of the company: this recipe does not take one.
