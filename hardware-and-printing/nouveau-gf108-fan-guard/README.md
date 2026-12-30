# Quiet fan on a GF108 card without touching the driver

**State: in use on our PC with this card, under a private name. This copy was renamed and tested with files standing in for the card.**

A stopgap for the problem that [nouveau-gf108-fan-speed](../nouveau-gf108-fan-speed/) explains and corrects in the driver. This one needs no patched kernel.

It is only for the GeForce GT 730 made with a GF108 chip (PCI ID 10de:0f02), with the nouveau driver. On any other card it does nothing.

## Problem

With nouveau the fan of this card runs at full speed whatever you ask for. The full speed of the fan is a duty cycle of 2.4%, and the driver does not know it. Of all the values of `pwm1`, only two are useful: 0 stops the fan, and 1 turns it at about 63% of its speed.

## What this does

A small service reads the temperature every 3 seconds:

| Temperature | Fan |
|---|---|
| below 70 °C | stopped |
| 70 °C or more, until it cools to 50 °C | slow (`pwm1` = 1) |
| 80 °C or more, until it cools to 65 °C | the driver's own control: loud |

**In doubt it is loud, never hot.** Without a reading, or when the service ends, the driver gets its control back. If the driver refuses it, the fan goes to full speed. If it is killed by force, the fan stays as it was until systemd starts it again, 5 seconds later.

The day your kernel has a corrected nouveau, it notices and does nothing.

## How to apply

    sudo ./gf108-fan-guard --needed && echo "this is for you"
    sudo install -m 755 gf108-fan-guard /usr/local/sbin/
    sudo install -m 644 gf108-fan-guard.service /etc/systemd/system/
    sudo systemctl daemon-reload
    sudo systemctl enable --now gf108-fan-guard

See what it does with `journalctl -u gf108-fan-guard`, and the temperature with `sensors`. **Watch the temperature on the first day.** Your case and your card are not ours.

To never stop the fan, run `sudo systemctl edit gf108-fan-guard` and add:

    [Service]
    Environment=SLOW=0

## How to undo

    sudo systemctl disable --now gf108-fan-guard
    sudo rm /usr/local/sbin/gf108-fan-guard /etc/systemd/system/gf108-fan-guard.service
    sudo systemctl daemon-reload

## Tested

- On our card, with two monitors: with the fan stopped it settled at 63 °C, and went above 70 °C after 40 minutes of work. At 1 it went from 53 to 44 °C in 40 seconds. The person at the PC says that 1 is quieter than 3, but can still be heard.
- `python3 test/test_guard.py`: every change of state, bad readings, a driver that refuses, a driver that arrives late (on our PC it took 76 seconds after the start), and other cards.

## Not tested

- Games or anything else that makes the card work hard for a long time.
- Any other GF108 card, and waking up from sleep.
