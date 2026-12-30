# WezTerm on GNOME: a title bar, sharper letters, and the usual copy and paste

**State: a recipe. The title bar and the keys are in use on our own PCs. The sharper letters are in use on one of them.**

For [WezTerm](https://wezterm.org/) on GNOME with Wayland. The lines go in `~/.wezterm.lua`; [`example.lua`](example.lua) is a whole file with all of them.

## No title bar, no buttons

On Wayland, GNOME leaves the title bar to each program, and WezTerm draws none by default there: the window cannot be moved, closed or resized with the mouse. This puts the buttons in the tab bar:

    config.window_decorations = 'INTEGRATED_BUTTONS|RESIZE'
    config.integrated_title_button_style = 'Gnome'

Drag by the tab bar, resize by the edges.

## Letters less sharp than on Windows

WezTerm does not follow the font settings of the desktop (fontconfig, GNOME Tweaks). It has its own:

    config.freetype_load_target = 'Light'
    config.freetype_render_target = 'HorizontalLcd'

For the rest of the desktop see [sharper-fonts](../sharper-fonts/).

## Ctrl+C that copies

With text selected, Ctrl+C copies; with nothing selected, it goes to the program, as always. Ctrl+V pastes. Shift+Insert also pastes from the clipboard, because that is what [clipboard histories](../../files-and-clipboard/clipboard-history-super-v/) press for you. The code is in `example.lua`.

## A second window with its own icon

`wezterm start --class my-work` gives the window another name. It only gets its own icon in the bar if there is a `.desktop` file with `StartupWMClass=my-work`.

If you add tabs from a script, use `wezterm cli --no-auto-start --class my-work spawn`. Without `--no-auto-start`, and with no window open, WezTerm starts a server with no window and puts the tabs there, where nobody sees them.

## How to undo

Take the lines out. WezTerm reads the file again by itself.

## Tested

On our own PCs, GNOME 50 on Ubuntu 26.04, with a nightly WezTerm of December 2026. The person who uses the letters said that they are better, and that they take some getting used to.

## Not tested

- `example.lua` as it is here: it is a shorter version of ours.
- Monitors whose subpixels are not in the order red, green, blue: there the letters get coloured edges. Take `HorizontalLcd` out.
