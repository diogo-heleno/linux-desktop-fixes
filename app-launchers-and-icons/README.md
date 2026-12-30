# Icons: a web app in its own window, one per browser profile, and names you can guess

**State: a recipe, in use on our own PCs (GNOME 50 on Ubuntu 26.04, Microsoft Edge). The commands are written here in a general form.**

All of these are small text files that end in `.desktop`, in `~/.local/share/applications` (only you) or `/usr/share/applications` (everybody). `desktop-file-validate file.desktop` says if one is wrong.

## A web app in a window of its own, with its own icon

    [Desktop Entry]
    Type=Application
    Name=Chat
    Exec=/usr/bin/microsoft-edge-stable --profile-directory=Default --app=https://chat.example.com/
    Icon=/usr/share/icons/hicolor/scalable/apps/chat.svg
    StartupWMClass=msedge-chat.example.com__-Default
    Categories=Network;

**The trap is `StartupWMClass`.** Without the right one, the window shows up under the icon of the browser. For Edge it is `msedge-`, the site, `__-` and the profile folder. To see the one of any open window: Alt+F2, type `lg`, Enter, then "Windows".

## One icon per browser profile

Work and home, always in the same place in the bar:

    [Desktop Entry]
    Type=Application
    Name=Edge · Work
    Exec=/usr/bin/microsoft-edge-stable --profile-directory="Profile 1" %U
    Icon=microsoft-edge
    StartupWMClass=microsoft-edge
    Categories=Network;WebBrowser;
    MimeType=text/html;x-scheme-handler/http;x-scheme-handler/https;

The names of the folders are in `~/.config/microsoft-edge`. To choose the one that opens links, write in `~/.config/mimeapps.list`:

    [Default Applications]
    x-scheme-handler/http=edge-home.desktop
    x-scheme-handler/https=edge-home.desktop

Without the first line, with the square brackets, the file is ignored and nothing says so.

## Icons on the desktop with a red cross

An icon copied to the desktop by a script does not open until you allow it. In your own session:

    f="$(xdg-user-dir DESKTOP)/chat.desktop"
    chmod +x "$f"
    gio set "$f" metadata::trusted true
    touch "$f"

The mark is kept by your session. With nobody logged in the command has nothing to talk to, and in our case it stayed there waiting: use `timeout 10` in a script.

## A name you can guess

"PDF Arranger" joins and cuts PDF files, but who would look for that name? Make your own entry, and hide the original with a file of the same name in a folder that comes first:

    # ~/.local/share/applications/join-pdf.desktop
    [Desktop Entry]
    Type=Application
    Name=Join and cut PDF
    Exec=pdfarranger %F
    Icon=com.github.jeromerobert.pdfarranger
    Categories=Office;
    MimeType=application/pdf;

    # /usr/local/share/applications/com.github.jeromerobert.pdfarranger.desktop
    [Desktop Entry]
    Type=Application
    Name=PDF Arranger
    Exec=pdfarranger %F
    NoDisplay=true

To write on a PDF and sign it, `firefox --new-window %u` is enough: Firefox has the tools and keeps your signature.

## An Edge or Chrome that really closes

It goes on running after its last window closes. A file `/etc/opt/edge/policies/managed/quiet.json` (for Chrome `/etc/opt/chrome/policies/managed/quiet.json`) turns that off:

    { "BackgroundModeEnabled": false, "HideFirstRunExperience": true }

## How to undo

Delete the files. For the default browser, delete the two lines or choose it again in Settings.

## Tested

Icons, names, profiles, default browser and red crosses: on our own PCs and in a virtual machine with a clean Ubuntu.

## Not tested

- These examples letter by letter: the names and the addresses are invented.
- Browsers from Flatpak or snap, which use other names for their windows.
