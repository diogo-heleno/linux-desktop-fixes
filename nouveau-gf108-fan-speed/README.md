# nouveau: fan at full speed on GF108 cards (GeForce GT 730 and others)

**State: tested in user space and in a virtual machine. NOT yet tested on the real card. Not submitted upstream yet.**

## Problem

With the nouveau driver, the fan of some GF108 cards gets loud when the driver loads and stays loud. Changing `pwm1` makes little difference: on our card 3, 10, 15, 20 and 40 sound about the same, and only 0 is quiet. With the proprietary driver on Windows the same card is quiet.

Our card is an MSI GeForce GT 730, GF108 (PCI ID 10de:0f02), VBIOS 70.08.ae.00.02.

## Cause

The card's VBIOS has a table that says how to turn a fan speed into a PWM duty cycle:

    duty = slope * speed + offset

On this card the slope is 140/4096 and the offset is -43/4096, so full speed is a duty cycle of only 2.4%. Nouveau does not read the table and uses the speed as the duty cycle. Asking for 3% already gives more than full speed.

NVIDIA explained these fields on the nouveau list [in February 2018](https://lists.freedesktop.org/archives/nouveau/2018-February/029761.html). The patch reads them and uses them, both to set the speed and to read it back.

## Which cards it changes

The patch leaves cards before Fermi alone. On Fermi and later it changes the fan speed of every card whose table has a scale other than 1.0.

## How to apply

The patch is for the Linux kernel. It applies to Ubuntu's 7.0.0-56 source and to mainline as of commit `ec4bfec84a86`.

If you build your own kernel, run this in the source tree and build as usual:

    patch -p1 < /path/to/0001-drm-nouveau-therm-scale-the-PWM-duty-cycle.patch

To build only the module on Ubuntu, you need `dpkg-dev`, `build-essential`, the headers of your kernel and the `deb-src` sources turned on. The source must be the exact version of your kernel. For 7.0.0-56:

    apt-get source linux=7.0.0-56.56
    cd linux-7.0.0
    patch -p1 < /path/to/0001-drm-nouveau-therm-scale-the-PWM-duty-cycle.patch
    make -C /usr/src/linux-headers-7.0.0-56-generic M="$PWD/drivers/gpu/drm/nouveau" modules
    strip --strip-debug drivers/gpu/drm/nouveau/nouveau.ko

If Secure Boot is on (`mokutil --sb-state`), sign the module now with a key enrolled on your computer. Otherwise the kernel refuses it and nouveau does not load.

Then install it. The original module stays where it is:

    sudo install -D -m 644 drivers/gpu/drm/nouveau/nouveau.ko /lib/modules/7.0.0-56-generic/updates/nouveau.ko
    sudo depmod 7.0.0-56-generic
    sudo update-initramfs -u -k 7.0.0-56-generic

Before you restart, have another way in, such as SSH or a second kernel in the boot menu, in case the screen stays black. After it, watch the temperature of the card with `sensors`: a slower fan means a warmer card.

A new kernel from your distribution brings back the original driver.

## How to undo

    sudo rm /lib/modules/7.0.0-56-generic/updates/nouveau.ko
    sudo depmod 7.0.0-56-generic
    sudo update-initramfs -u -k 7.0.0-56-generic

Restart, and the original driver is back.

If you do not want to build a kernel module, [nouveau-gf108-fan-guard](../nouveau-gf108-fan-guard/) is a small service that keeps the fan quiet with the original driver.

## Tested

- The real fan code of nouveau, with the patch, built in user space and run against the VBIOS of our card with emulated PWM registers. A speed of 40% gives a duty cycle of 2/540 and 100% gives 13/540. The duty cycle never goes down as the speed goes up, and gradual changes reach their target.
- The module builds without warnings for Ubuntu's 7.0.0-56 kernel, and loads in a virtual machine that does not have the card.
- On the real card, with the **original** driver: `pwm1` at 1 is quieter than at 3. This fits the table, which puts 1 at about 63% of full speed and 3 above full speed.

## Not tested

- The patched driver on the real card: neither the noise nor the temperature.
- Any other card.
- The commands above, exactly as written. We used scripts that do the same steps.
