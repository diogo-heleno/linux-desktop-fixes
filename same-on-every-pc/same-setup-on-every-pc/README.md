# The same setup on every PC, and a change that breaks one undoes itself

**State: notes on how we do it, no program. In use on our own PCs since the end of December 2026.**

With two or more Linux PCs, each one slowly becomes different. We keep the setup in one folder in git (Ansible), and every PC follows it.

## The parts

1. **One file for all, one small file per PC.** The common one has the programs, drives, icons and settings. The one of the PC has its name, its printer and little else.
2. **A second run changes nothing.** That is the first test of every change: apply twice, and the second has to say `changed=0`.
3. **A check that looks at results, not at steps.** Programs that answer, drives that open, a file that comes back from the backup. It ends in one of three ways: complete, incomplete (something agreed is still missing) or failed.
4. **The change arrives by itself.** Every 5 minutes a server that is always on looks at which PCs are on and brings them what they lack. The PCs hold no key to the server.
5. **It undoes itself.**

## Undoing

On each PC, with nobody watching:

1. Run the check and keep the list of what already fails.
2. Take a [snapshot](../../updates-and-backups/timeshift-on-a-small-disk/).
3. Apply the change.
4. Run the check again, twice with a minute between. **Only what fails now and did not fail before counts.**
5. If there is something, copy `/etc`, `/usr`, `/opt`, `/boot` and `/var/lib/dpkg` back from the snapshot with rsync (without the passwords, the machine id, the SSH host keys and the saved networks), and apply the setup of before. No restart.

A change that was undone does not go to the other PCs.

## What we learned

- If the same thing still fails after undoing, it was not the change. The server was down.
- A printer that is off is not a broken PC. A locked screen is not one either: GNOME turns all extensions off behind it.
- Run it as a service of the PC (`systemd-run`). Otherwise a lost connection cuts it in the middle.
- A PC switched off in the middle has to finish at the next start, with the snapshot **of before**, not a new one.
- One lock from the first change to the last, the undoing included.
- What the user changed by hand should stay: see [dconf-apply-changes](../dconf-apply-changes/).
- In Ansible, `register: vpn` replaces a variable called `vpn` for all the steps after it. One such name made an install fail here. It undid itself.
- SSH with keys only (`PasswordAuthentication no`, `KbdInteractiveAuthentication no`), and the firewall on.

## Tested

- In a virtual machine: two changes that break the PC, undone; a PC switched off in the middle, finished at the next start.
- On a real PC: a change arrived in under 5 minutes, with the open programs left alone, and a broken one was undone by the PC.

## Not tested

- More than a few PCs, and PCs with several users.
