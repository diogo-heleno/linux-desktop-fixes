# A network scanner that saves to a server it cannot reach

**State: a recipe, in use on one of our PCs with a Brother network scanner. The person who uses it confirmed that scans arrive.**

## Problem

Many office scanners save straight to a shared folder (SMB). Put the scanner in another house, with the server only reachable over a VPN such as Tailscale, and it cannot: the scanner has no VPN.

## What this does

A PC in the same house, which is on the VPN, hands the connection on. The scanner believes that the PC is the server. Nothing is opened or stored on the PC, and the PC does not know the password: it only passes the bytes.

It uses a part of systemd that is already there, `systemd-socket-proxyd`. No new program.

## How to apply

In this example the scanner is `192.168.1.50`, the server is `server.example`, and `192.168.1.250` is a free address **outside the range that your router gives out**.

**1. A second, fixed address for the PC.** Scanners often want an IP address and not a name, and the PC's own one may change.

    ping -c2 192.168.1.250          # nobody may answer
    nmcli connection show           # the name of your connection
    sudo nmcli connection modify "Wired connection 1" +ipv4.addresses 192.168.1.250/24
    sudo nmcli device reapply enp3s0

**2. The passage.** Copy [`scanner.socket`](scanner.socket) and [`scanner.service`](scanner.service) to `/etc/systemd/system`, with your address and your server.

    sudo systemctl daemon-reload
    sudo systemctl enable --now scanner.socket

**3. Only the scanner gets in.** If the firewall is on:

    sudo ufw allow proto tcp from 192.168.1.50 to 192.168.1.250 port 445 comment scanner

**4. In the scanner**, change the server to `\\192.168.1.250\share`. The account and the password stay the same.

## How to undo

    sudo systemctl disable --now scanner.socket
    sudo rm /etc/systemd/system/scanner.socket /etc/systemd/system/scanner.service
    sudo nmcli connection modify "Wired connection 1" -ipv4.addresses 192.168.1.250/24
    sudo nmcli device reapply enp3s0
    sudo ufw delete allow proto tcp from 192.168.1.50 to 192.168.1.250 port 445

## To know

- **With the PC off or asleep, no scans.**
- The PC cannot share folders of its own with Samba on that same address.
- Check the clock of the scanner. With a wrong one, some servers refuse the password. Ours was wrong after the move.

## Tested

With one Brother scanner and a Synology NAS, over Tailscale, on Ubuntu 26.04.

## Not tested

- These two files exactly as written: ours are made by a script.
- Scanners that only know the old SMB1.
