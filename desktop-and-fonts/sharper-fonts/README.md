# Letters as sharp as on Windows, on the same monitor

**State: a recipe. A version of it is in use on one of our PCs, put there by hand, and the person who uses it said the letters are better. The file here is tidied up and was tested in a container only.**

For ordinary monitors (about 1920×1080 on 21 to 24 inches). On a high-resolution screen you probably do not need it.

## Problem

After moving a PC from Windows to Linux, the same monitor looks less sharp.

## Cause

Two different things, and the second one mattered more to us:

1. GNOME draws letters in shades of grey and hardly fits them to the pixels. Windows uses the colour of the three subpixels, which is three times finer from side to side, and fits the letters to the pixels.
2. **The letters are not the same ones.** Web pages ask for Arial or Segoe UI. If they are not installed, the browser uses others, such as Liberation or Noto.

A screenshot does not settle it: it shows what the PC draws, not what the monitor gets. If only one monitor looks bad, look at the cable first. An old VGA cable can be the reason.

## How to apply

**1. How letters are drawn.**

    gsettings set org.gnome.desktop.interface font-antialiasing rgba
    gsettings set org.gnome.desktop.interface font-hinting full
    gsettings set org.gnome.desktop.interface font-rendering manual

The third one is for the newer GNOME programs, which otherwise decide by themselves.

**2. For the browsers and the other programs**, copy [`fonts.conf`](fonts.conf). If you already have one, keep a copy of it.

    install -D -m 644 fonts.conf ~/.config/fontconfig/fonts.conf

**3. The fonts of Windows.** The file asks for Segoe UI, Arial, Times New Roman and Consolas, and does nothing for the ones you do not have. **They belong to Microsoft and are not in this repository.** Look at your Windows licence before you copy them from `C:\Windows\Fonts` to `~/.local/share/fonts`. Arial and Times New Roman are also in the Ubuntu package `ttf-mscorefonts-installer`, with a licence of its own. Without any of them, use only steps 1 and 2.

**4.** Run `fc-cache -f`, then log out and back in.

For WezTerm, which ignores all this, see [wezterm-on-gnome](../wezterm-on-gnome/).

## How to see what is used

    fc-match sans-serif family hintstyle rgba
    fc-match 'system\-ui' family

The backslash is needed: without it, `system-ui` is read as a font "system" of size "ui", and the answer is wrong. We lost some time to this.

## How to undo

    rm ~/.config/fontconfig/fonts.conf
    fc-cache -f
    gsettings reset org.gnome.desktop.interface font-antialiasing
    gsettings reset org.gnome.desktop.interface font-hinting
    gsettings reset org.gnome.desktop.interface font-rendering

## Tested

- `fonts.conf` in a clean Ubuntu 26.04 container, with stand-ins that carry the names of the four fonts: each general name leads to the right one, and other fonts are not changed.
- On a real PC with two monitors, GNOME 50 and Edge, with an earlier form of the file: better, by eye.

## Not tested

- This exact file on a real desktop.
- Monitors with the subpixels in another order, or turned on their side: there `rgba` gives coloured edges. Use `grayscale` instead.
