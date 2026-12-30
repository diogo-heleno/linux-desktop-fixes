# One printer, one entry in the print window

**State: a private version is in use on our own PCs with two Epson ink printers. This one is translated and tested with stand-ins for CUPS.**

## Problem

On Ubuntu the same printer shows up two or three times in the print window, with names that are almost the same. One of them may not work.

## Cause

There are three sources: the queue you made, the one that `cups-browsed` makes by itself for every printer it hears on the network, and the printer itself, which the programs also find on the network. Turning `cups-browsed` off is not enough.

**The programs join yours with the one they find only if both have the same name.** That is the name the printer announces, with `_` in place of everything that is not a letter or a number.

## How to apply

Turn the printer on. See its name and address (package `cups-ipp-utils`):

    ippfind _ipps._tcp -x echo '{service_name} | {service_uri}' \;

For `ACME 1000 Series | ipps://acme.local:631/ipp/print` the commands are:

    sudo ./one-printer-queue ACME_1000_Series ipps://acme.local:631/ipp/print
    sudo ./one-printer-queue --only ACME_1000_Series

- The first makes a queue without a driver (IPP Everywhere), makes it the default and removes other queues to the same address.
- The second turns `cups-browsed` off and removes the queues it made. **Name every printer you want to keep**, with a queue made in the first step.
- For A4 paper, put `PAPER=iso_a4_210x297mm` after `sudo`.

**With the printer off nothing changes**: the script says `MISSING` and leaves what you had. Run it again later.

`lpstat -e` shows what the programs will show.

## How to undo

    sudo lpadmin -x ACME_1000_Series
    sudo systemctl unmask cups-browsed
    sudo systemctl enable --now cups-browsed

`cups-browsed` makes its queues again in a few seconds.

## Tested

- `python3 test/test_queue.py`: printer off, queue refused, second run, and `cups-browsed` using our name. No CUPS needed.
- The private version, on real PCs: one entry in the print windows, and pages printed.

## Not tested

- This copy with a real CUPS.
- Printers that need the maker's driver, printers on USB, and print servers with a password.
- Two printers of the same model on one network.
