# A nightly backup of the home folder to a NAS, with restic

**State: a recipe, in use on our own PCs. A file is restored and compared as part of our checks.**

Nothing here is new: it is [restic](https://restic.net/) with [rclone](https://rclone.org/), put together so that it runs with nobody looking, on a PC that is not always on.

## How to apply

    sudo apt install restic rclone
    sudo install -d -m 700 /etc/nightly-backup

Put four files in `/etc/nightly-backup`, all with mode 600:

- `password`: the password of the restic repository. **Keep a copy of it somewhere else. Without it the backup is worth nothing.**
- `nas-password`: the password of the account on the NAS, in plain text.
- `rclone.conf`: `[nas]`, `type = webdav`, `vendor = other`, `url = http://nas.example:5005`, `user = backup`, one per line. Use plain `http` only inside your network or over a VPN.
- `exclude`: what stays out, such as `/home/*/.cache` and `node_modules`.

Copy [`nightly-backup`](nightly-backup) to `/usr/local/sbin` (mode 755), and [`nightly-backup.service`](nightly-backup.service) and [`nightly-backup.timer`](nightly-backup.timer) to `/etc/systemd/system`. Then:

    sudo nightly-backup init
    sudo systemctl daemon-reload
    sudo systemctl enable --now nightly-backup.timer

`nightly-backup` followed by any restic command runs it on the same repository.

## See that it works

A backup that nobody has restored is only a hope. Do this now, and again from time to time:

    sudo nightly-backup snapshots
    sudo nightly-backup dump latest /home/you/some-file | cmp - /home/you/some-file && echo the same

Check the age of the last snapshot from **another** machine. A PC whose backup has died does not say so.

## Traps

- `rclone obscure` gives a different result each time. In a file made by Ansible that is a change at every run. The script makes it at the moment it runs.
- `restic` ends with 3 when it could not read some files (a program had them open). The backup is there. The script writes that down and does not call it a failure.
- `--one-file-system` keeps network drives out.
- `Persistent=true` in the timer runs a backup that was missed as soon as the PC is on again.
- If the PC can also delete backups, so can somebody who gets into it. Keep a second copy that the PC cannot reach.

## How to undo

**First save `/etc/nightly-backup/password` somewhere else: without it the backups on the NAS cannot be opened.**

    sudo systemctl disable --now nightly-backup.timer
    sudo rm /etc/systemd/system/nightly-backup.* /usr/local/sbin/nightly-backup
    sudo rm -r /etc/nightly-backup /var/cache/nightly-backup

The backups stay on the NAS.

## Tested

A private version, on real PCs with a Synology NAS over WebDAV: the nightly run, and a restored file equal to the original.

## Not tested

- These files with these names.
- Cleaning up old backups (`restic forget --prune`): ours is done from another machine.
