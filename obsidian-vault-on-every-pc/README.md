# The same Obsidian vault on every PC, without copies in conflict

**State: a recipe, in use on our own PCs, with a server that is always on in the middle. The list here was tested between two real Syncthings on one machine.**

## Problem

[Obsidian](https://obsidian.md/) keeps a vault in a normal folder, so [Syncthing](https://syncthing.net/) can keep it equal on several PCs. But soon there are files called `workspace.sync-conflict-…json`, and a PC opens with the notes that were open on another one. We had ten of those files.

## Cause

`.obsidian/workspace.json` holds which notes and panes are open. Obsidian writes it all the time, on each PC, and each time with something else.

## How to apply

1. **Before you share the folder**, copy [`stignore.example`](stignore.example) to `.stignore` in the vault, **on every device**. Syncthing does not send this file to the others. On a phone, write the same lines in the app, in the ignore patterns of the folder.
2. Share the vault in Syncthing. Themes, plugins and settings (the rest of `.obsidian`) travel with it.
3. In the folder, under "File Versioning", choose "Trash Can". Ours keeps 30 days.
4. Open the vault in Obsidian on each PC, once.

If the vault was shared before, look for the copies that are already there. Look at them before you delete them: a **note** in conflict may have text that is nowhere else.

    find ~/Vault -name '*.sync-conflict-*'

If you also share [the whole home folder](../home-folder-on-every-pc/), take the vault out there, in `~/.stignore`: two shared folders over the same files make copies of copies.

## To know

- Plugins travel too, with their settings. A plugin that keeps a password in its settings sends it to every device.
- The same note changed on two PCs without a network between them still makes a copy in conflict. This recipe only stops the one that comes every day.
- **"Up to Date" is only about this PC and what it has heard.** With the other side off, it also says that. Look if the other device is connected, and if the folder shows an error.
- It is not a backup. A note deleted here is deleted everywhere, except for the 30 days above.

## How to undo

Remove the folder in Syncthing on each device. The notes stay where they are. Delete `.stignore`.

## Tested

- `python3 test/test_ignore.py`, with Syncthing 2.2.0: the notes and the settings arrive, each side keeps its own `workspace.json`, and there is no copy in conflict. **Without the list the problem is there**, so the test does see it.
- The recipe with Obsidian itself, on our own PCs.

## Not tested

- `workspace-mobile.json` on a phone: the test only uses the file of the PCs.
- Obsidian Sync at the same time on the same vault. Use one or the other.
