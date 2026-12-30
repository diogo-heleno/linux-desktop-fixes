# A network scanner that saves to a server it cannot reach

**State: a recipe, in use on one of our PCs with a Brother network scanner. The person who uses it confirmed that scans arrive.**

## Problem

Many office scanners save straight to a shared folder (SMB). Put the scanner in another house, with the server only reachable over a VPN such as Tailscale, and it cannot: the scanner has no VPN.

## What this does

A PC in the same house, which is on the VPN, hands the connection on. The scanner believes that the PC is the server. The PC opens port 445 on that address and stores nothing. It does not know the password: it only passes the bytes.

It uses a part of systemd that is already there, `systemd-socket-proxyd`. No new program.

## How to apply

In this example the scanner is `192.168.1.60`, the server is `server.example`, and `192.168.1.250` is a free address **outside the range that your router gives out**.

**1. A second, fixed address for the PC.** Scanners often want an IP address and not a name, and the PC's own one may change.

    ping -c2 192.168.1.250          # nobody may answer
    nmcli connection show           # the name of your connection
    sudo nmcli connection modify "Wired connection 1" +ipv4.addresses 192.168.1.250/24
    sudo nmcli device reapply enp3s0

**2. Only the scanner gets in.** **Turn the firewall on first (Ubuntu ships with it off).** Without it, any device in the house can reach the login of your server through this PC.

    sudo ufw allow proto tcp from 192.168.1.60 to 192.168.1.250 port 445 comment scanner
    sudo ufw enable
    sudo ufw status

If you reach this PC over SSH, run `sudo ufw allow OpenSSH` before `enable`, or you lock yourself out. The firewall also closes what other programs on this PC offer to the network: allow those too.

**3. The passage.** Copy [`scanner.socket`](scanner.socket) and [`scanner.service`](scanner.service) to `/etc/systemd/system`, with your address and your server.

    sudo systemctl daemon-reload
    sudo systemctl enable --now scanner.socket

**4. In the scanner**, change the server to `\\192.168.1.250\share`. The account and the password stay the same.

## How to undo

    sudo systemctl disable --now scanner.socket
    sudo rm /etc/systemd/system/scanner.socket /etc/systemd/system/scanner.service
    sudo nmcli connection modify "Wired connection 1" -ipv4.addresses 192.168.1.250/24
    sudo nmcli device reapply enp3s0
    sudo ufw delete allow proto tcp from 192.168.1.60 to 192.168.1.250 port 445

If the firewall was off before, `sudo ufw disable` turns it off again.

## To know

- **With the PC off or asleep, no scans.**
- The PC cannot share folders of its own with Samba on that same address.
- Check the clock of the scanner. With a wrong one, some servers refuse the password. Ours was wrong after the move.

## Tested

With one Brother scanner and a Synology NAS, over Tailscale, on Ubuntu 26.04.

## Not tested

- These two files exactly as written: ours are made by a script.
- Scanners that only know the old SMB1.
