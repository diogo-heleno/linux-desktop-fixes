# The same personal folder on every PC, with Syncthing

**State: a recipe, in use on our own PCs, with a NAS that is always on in the middle.**

[Syncthing](https://syncthing.net/) can keep the whole home folder equal on several PCs. The hard part is what must **not** travel.

## The order matters

**Write the list of what stays out before you add the folder.** Without it, the first thing to leave your PC would be the keys, the keyring and the browser passwords.

1. Copy [`stignore.example`](stignore.example) to `~/.stignore` and read it line by line.
2. For a big home folder, let the kernel watch more files: `echo 'fs.inotify.max_user_watches=524288' | sudo tee /etc/sysctl.d/60-syncthing.conf`, then `sudo sysctl --system`.
3. Add the folder in Syncthing, on the first PC, and share it with the machine that is always on.
4. On the second PC do the same, **with the list in place first**.
5. Look at the list of files in Syncthing. Nothing that starts with a dot may be there.

On the machine that is always on, turn on "Staggered File Versioning". What you delete or change on a PC can then be found there. We keep six months.

## What stays out, and why

| What | Why |
|---|---|
| everything hidden (`/.*`) and `/snap` | open databases of the programs, and the identity of this PC: keys, keyring, Syncthing itself |
| lock files, half-made downloads | they only make sense while the program is open |
| `.pst`, disks of virtual machines | copied while in use, they arrive broken |
| `.git`, `node_modules` | thousands of small files; git has its own way |
| a folder that is already synchronised in another way | two programs on one folder make copies of copies. For an Obsidian vault see [here](../obsidian-vault-on-every-pc/) |

## To know

- **It is not a backup.** A file deleted here is deleted everywhere, except for the versions above.
- The same file changed on two PCs without a network between them: both stay, one with `sync-conflict` in its name.
- The first time, it may seem stuck, with one processor busy and the folders appearing slowly. Restarting Syncthing solved it for us, twice. We do not know why.
- In a house with a slow connection, a big file fills it and the whole PC seems slow. Set a limit for sending, in the settings of the connection.

## How to undo

Remove the folder in Syncthing on each PC. The files stay where they are.

## Tested

On our own PCs with a NAS: a new file arrived in 13 seconds, and one from the NAS in 3. A PC that already had files: they were joined, and nothing was deleted.

## Not tested

- Windows and Linux on the same folder.
- `stignore.example` as it is here: it is ours without the private lines.
