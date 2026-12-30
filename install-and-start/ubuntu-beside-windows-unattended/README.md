# Ubuntu beside Windows, with no USB stick and nobody at the PC

**State: notes, no program. We did it twice on real PCs, from another house, after many tests in virtual machines. Our scripts are not here: they are tied to our network, and one wrong line erases a disk.**

What made it safe, and the traps we met. If you can sit at the PC with a USB stick, do that: it is simpler.

## The idea

1. Windows makes room: it shrinks C: and makes an 8 GB FAT32 partition at the end, with the files of the Ubuntu image.
2. Windows sends **only the next start** to that partition.
3. The installer runs from memory, by itself, and installs in the free space only.
4. Linux starts once. Somebody enters it from outside and says "stay". **Without that word, the PC goes back to Windows by itself.**

## What to check before touching anything

- A backup of today, with a few files restored from it and compared.
- BitLocker off, hibernation and fast start off, no update waiting for a restart, disk without errors, GPT.
- With Secure Boot on: the board must have the Microsoft key that signs Ubuntu ("Microsoft Corporation UEFI CA 2011").
- `Get-PartitionSupportedSize -DriveLetter C` says how far C: can shrink. It is often much less than the free space.
- With several disks: choose by serial number, and make the others read-only in the installer (`blockdev --setro`).

## The one-time detour

In Windows, as administrator, with the loader of the installer copied to a folder of the EFI partition:

    bcdedit /copy "{bootmgr}" /d "Linux installer"
    bcdedit /set "{the-new-id}" path \EFI\installer\shimx64.efi
    bcdedit /set "{fwbootmgr}" displayorder "{bootmgr}" /addfirst
    bcdedit /set "{fwbootmgr}" bootsequence "{the-new-id}"

`bootsequence` counts for one start only. A power cut in the middle of the install brings you back to Windows.

## The install

In `autoinstall.yaml`, use the free space and leave the order of the start alone:

    storage:
      version: 2
      grub: { reorder_uefi: false }
      layout: { name: lvm, mode: use_gap, match: { path: /dev/sdX } }

`toram noprompt` in the start options lets the installer leave the disk, and restart without waiting for a key. With LVM, Linux can take the space of Windows later, while running.

## Traps

- **Windows puts the entry of the installer back at the top** each time it starts. Delete the loader file from the EFI partition as soon as the installer has started. The board should skip an entry whose file is missing (the one of our virtual machine did).
- **Some boards make an entry by themselves** for every partition with a folder `EFI/Boot`, and put it first. Rename that folder in the installer partition when you are done.
- **The installer looks for updates before your last step**, for many minutes, with no sign of life. A file `/etc/apt/apt.conf.d/zzzzz-none` that clears `Unattended-Upgrade::Allowed-Origins` and `Origins-Pattern` stops it. The name matters: the installer has its own `zzzz-` file, and the last one wins.
- **`console=` options are copied to the installed system**: see [boot-without-serial-console](../boot-without-serial-console/).
- **Tailscale refuses the identity of the Windows** on the same PC ("node OS changed since last connection"). A test server of your own does not show this. Linux needs its own identity, approved by you in time, before the PC goes back to Windows.
- **Old boards:** Ubuntu updates the list of forbidden keys in the board by itself (`secureboot-db.service`). Far away from an old board, mask it until you are sure.
- A failed install leaves half-made partitions. Delete them by hand before you try again.

## The way back

Before the "stay", a service in the new Linux waits some minutes, puts Windows first again with `efibootmgr` and restarts. The order of the steps for "stay" is important: **first write the mark on the disk, then change the order of the start.** The other way round, a power cut between the two leaves the PC restarting for ever.

## Later: Windows goes, Linux takes its space

With LVM: delete the Windows partitions, make an LVM partition in the hole, then `pvcreate`, `vgextend`, `lvextend -l +100%FREE -r`. In a virtual machine the Linux went from 54 to 217 GB while running. Remove `EFI/Microsoft` too, and copy the loader of Ubuntu to `EFI/Boot`. **There is no way back from this one.**

## Tested

- In virtual machines, with a real Windows 11: the whole path; the power cut twice in the middle of the install; an installer that refuses; a Linux that nobody confirms. After each one, Windows started. After a failed or a finished install, its partitions were the same byte for byte.
- On two real PCs, with one disk and with three.

## Not tested

- Taking the space of Windows on a real PC.
- A power cut in the seconds when the EFI partition is written. Then neither may start, and you need a USB stick.
- PCs with BitLocker.
