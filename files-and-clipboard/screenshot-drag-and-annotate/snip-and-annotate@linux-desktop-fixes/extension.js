// Super+Shift+S as on Windows, on top of GNOME's own capture (which already copies the picture and saves the file):
//   - nothing is selected at the start: you drag, let go, and the picture is taken;
//   - the notice that follows opens the picture to draw on it (annotate-picture), by clicking on it or on its button.
// PrtScn stays exactly as GNOME made it. This leans on inner names of GNOME Shell 50 (_areaSelector, _onCaptureButtonClicked):
// if a future version changes them, the shortcut opens GNOME's normal capture, where Enter takes it, and nothing else is lost.
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Meta from 'gi://Meta';
import Shell from 'gi://Shell';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';

const SCREENSHOT_ONLY = 2;      // UIMode.SCREENSHOT_ONLY, not exported
const ON_SCREEN = 9000;         // ms the notice stays; GNOME's 4000 is short to read it and get there
const SMALLEST = 5;             // a click, or a hand that shook: not a picture
const ANNOTATE = '/usr/local/bin/annotate-picture';

export default class SnipAndAnnotate extends Extension {
    enable() {
        this._notice = null;
        Main.wm.addKeybinding('snip', this.getSettings(), Meta.KeyBindingFlags.IGNORE_AUTOREPEAT,
            Shell.ActionMode.ALL & ~(Shell.ActionMode.LOCK_SCREEN | Shell.ActionMode.UNLOCK_SCREEN | Shell.ActionMode.LOGIN_SCREEN),
            () => this._snip().catch(logError));
        Main.screenshotUI.connectObject('screenshot-taken', (_ui, file) => this._tell(file), this);
    }

    disable() {
        Main.wm.removeKeybinding('snip');
        Main.screenshotUI.disconnectObject(this);
        this._letGo?.();
        this._notice = null;
        if (this._timer)
            GLib.source_remove(this._timer);
        this._timer = 0;
    }

    async _snip() {
        const ui = Main.screenshotUI;
        if (ui.visible)
            return;
        const area = ui._areaSelector;
        await ui.open(SCREENSHOT_ONLY);
        if (!ui.visible || !area?._updateSelectionRect || !ui._onCaptureButtonClicked || !ui._selectionButton)
            return;
        const empty = () => {       // off the screen: any press starts a new area. GNOME puts its own back on closing
            area._startX = area._startY = area._lastX = area._lastY = -200;
            area._updateSelectionRect();
        };
        ui._selectionButton.checked = true;
        empty();
        let start = null;
        const signals = [
            [area, area.connect('drag-started', () => (start = global.get_pointer()))],
            [area, area.connect('drag-ended', () => {
                const [x, y] = global.get_pointer();
                if (start && (Math.abs(x - start[0]) > SMALLEST || Math.abs(y - start[1]) > SMALLEST))
                    ui._onCaptureButtonClicked().catch(logError);
                else
                    empty();
            })],
            [ui, ui.connect('closed', () => this._letGo?.())],
        ];
        this._letGo = () => {
            signals.forEach(([o, id]) => o.disconnect(id));
            this._letGo = null;
        };
    }

    _tell(file) {
        const source = Main.messageTray.getSources().find(s => s.icon instanceof Gio.ThemedIcon &&
            s.icon.get_names().includes('screenshooter-symbolic'));
        const notice = source?.notifications.at(-1);
        if (!notice)
            return;
        const annotate = () => {
            Gio.Subprocess.new([ANNOTATE, file.get_path()], Gio.SubprocessFlags.NONE);
            Main.panel.closeCalendar();
        };
        notice.body = 'You can paste it now. Click here to add arrows and text.';
        notice.addAction('Arrows and text', annotate);
        notice.activate = () => {        // a click on the notice: the editor instead of the picture viewer
            annotate();
            notice.destroy();
        };
        // Stays in the list by the clock until the next picture: the banner is gone in a few seconds.
        notice.isTransient = false;
        if (this._notice && this._notice !== notice)
            this._notice.destroy();
        this._notice = notice;
        if (this._timer)
            GLib.source_remove(this._timer);
        this._timer = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 1000, () => {
            this._timer = 0;
            if (Main.messageTray._notification === notice)
                Main.messageTray._updateNotificationTimeout?.(ON_SCREEN);
            return GLib.SOURCE_REMOVE;
        });
        notice.connect('destroy', () => {
            if (this._notice === notice)
                this._notice = null;
        });
    }
}
