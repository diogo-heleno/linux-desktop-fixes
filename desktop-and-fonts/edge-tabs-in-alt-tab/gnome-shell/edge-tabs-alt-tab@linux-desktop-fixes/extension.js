// SPDX-License-Identifier: GPL-2.0-or-later
// EntryList (the title under the row: vfunc_get_preferred_height, vfunc_allocate, highlight) and the keys of Switcher are
// adapted from WindowSwitcher and WindowSwitcherPopup in js/ui/altTab.js of GNOME Shell 50, which is under GPL-2.0-or-later:
// https://gitlab.gnome.org/GNOME/gnome-shell. Changed in December 2026 to show browser tabs next to the windows.
// The licence is in the file COPYING of the folder gnome-shell.
//
// Alt+Tab shows the windows and the recent Edge tabs together, as on Windows. The tabs come from our Edge extension
// through its native messaging host (session D-Bus). With no tabs (Edge closed, link down) or on any error, Alt+Tab is
// GNOME's own. Super+Tab is never touched. Leans on inner names of GNOME Shell 50 (_startSwitcher, SwitcherPopup,
// WindowIcon).
import Clutter from 'gi://Clutter';
import Cogl from 'gi://Cogl';
import GdkPixbuf from 'gi://GdkPixbuf';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import GObject from 'gi://GObject';
import Meta from 'gi://Meta';
import Pango from 'gi://Pango';
import Shell from 'gi://Shell';
import St from 'gi://St';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as AltTab from 'resource:///org/gnome/shell/ui/altTab.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as SwitcherPopup from 'resource:///org/gnome/shell/ui/switcherPopup.js';

import {merge, pickWindow, quickTarget, sanitize} from './order.js';

const NAME = 'io.github.LinuxDesktopFixes.EdgeTabs';
const PATH = '/io/github/LinuxDesktopFixes/EdgeTabs';
const IFACE = `<node><interface name="${NAME}">
  <method name="Publish"><arg type="s" direction="in"/><arg type="b" direction="out"/></method>
  <method name="Activated"><arg type="u" direction="in"/><arg type="s" direction="in"/><arg type="b" direction="in"/></method>
  <signal name="Activate"><arg type="u"/><arg type="i"/></signal>
  <signal name="Ready"/>
  <signal name="Stop"><arg type="b"/></signal>
</interface></node>`;
const KEYS = ['switch-applications', 'switch-applications-backward', 'switch-windows', 'switch-windows-backward'];
// only real browser windows: web apps ("--app=") are "msedge-<site>__-<profile>" and hold no tabs
const EDGE = /^microsoft-edge(-beta|-dev)?$/i;
const TITLE_WAIT = 1500;        // ms for the Edge to switch the tab and for the window to say so

function openWindows() {
    const all = global.display.get_tab_list(Meta.TabList.NORMAL_ALL, null);
    return all.map(w => w.is_attached_dialog() ? w.get_transient_for() : w)
        .filter((w, i, a) => !w.skip_taskbar && a.indexOf(w) === i);
}

const edgeWindows = () => openWindows().filter(w => EDGE.test(w.get_wm_class() ?? ''));

// The bytes of a preview become pixels in memory, and pixels become a picture on the card: nothing touches the disk. A
// picture is opened by a loader in another process and the shell waits for it (20 ms on a loaded machine; the "async"
// call of GdkPixbuf waits too, measured), so: only what the switcher shows, when it opens, one at a time with a frame
// between them.
const toOpen = [];
let opening = 0;

function openPicture(photo, ready) {
    if (photo.pixbuf) {
        ready(photo.pixbuf);
        return;
    }
    toOpen.push([photo, ready]);
    opening ||= GLib.timeout_add(GLib.PRIORITY_DEFAULT, 16, () => {
        const [p, tell] = toOpen.shift();
        try {
            const bytes = new GLib.Bytes(GLib.base64_decode(p.preview));
            p.pixbuf ??= GdkPixbuf.Pixbuf.new_from_stream(Gio.MemoryInputStream.new_from_bytes(bytes), null);
            tell(p.pixbuf);
        } catch (e) {
            console.debug('edge-tabs-alt-tab: preview not opened', e.name);     // the tab keeps its icon
        }
        if (toOpen.length)
            return GLib.SOURCE_CONTINUE;
        opening = 0;
        return GLib.SOURCE_REMOVE;
    });
}

function forgetPictures() {
    if (opening)
        GLib.source_remove(opening);
    opening = 0;
    toOpen.length = 0;
}

function picture(pixbuf, size) {
    const content = St.ImageContent.new_with_preferred_size(pixbuf.width, pixbuf.height);
    content.set_bytes(global.stage.context.get_backend().get_cogl_context(), pixbuf.read_pixel_bytes(),
        pixbuf.has_alpha ? Cogl.PixelFormat.RGBA_8888 : Cogl.PixelFormat.RGB_888, pixbuf.width, pixbuf.height,
        pixbuf.rowstride);
    return new St.Icon({gicon: content, icon_size: size, x_expand: true, y_expand: true,
        x_align: Clutter.ActorAlign.CENTER, y_align: Clutter.ActorAlign.CENTER});
}

function caption(text) {
    const label = new St.Label({text, style_class: 'edge-tabs-title', x_align: Clutter.ActorAlign.CENTER});
    label.clutter_text.ellipsize = Pango.EllipsizeMode.END;
    return label;
}

const TabIcon = GObject.registerClass(
class EdgeTabIcon extends St.BoxLayout {
    _init(tab, edge) {
        super._init({style_class: 'alt-tab-app', orientation: Clutter.Orientation.VERTICAL});
        const scale = St.ThemeContext.get_for_stage(global.stage).scale_factor;
        const box = new St.Widget({layout_manager: new Clutter.BinLayout()});
        box.set_size(128 * scale, 128 * scale);
        const site = new St.Icon({icon_size: 64, x_expand: true, y_expand: true,
            x_align: Clutter.ActorAlign.CENTER, y_align: Clutter.ActorAlign.CENTER});
        if (tab.icon)
            site.gicon = Gio.BytesIcon.new(new GLib.Bytes(GLib.base64_decode(tab.icon)));
        else
            site.icon_name = 'web-browser-symbolic';
        box.add_child(site);
        let badge = null;
        if (edge) {             // the small Edge mark: this is a tab, not a window
            badge = edge.create_icon_texture(32);
            badge.x_expand = badge.y_expand = true;
            badge.x_align = badge.y_align = Clutter.ActorAlign.END;
            box.add_child(badge);
        }
        if (tab.photo) {
            let here = true;
            this.connect('destroy', () => (here = false));
            openPicture(tab.photo, pixbuf => {
                if (!here)
                    return;
                // as a window: the picture, with the mark in its corner (here the site's, which tells the tabs apart)
                badge?.destroy();
                site.icon_size = 48;
                site.x_align = site.y_align = Clutter.ActorAlign.END;
                box.insert_child_below(picture(pixbuf, 128), site);
            });
        }
        this.add_child(box);
        this.label = caption(tab.title);
        this.add_child(this.label);
    }
});

const EntryList = GObject.registerClass(
class EdgeTabsList extends SwitcherPopup.SwitcherList {
    _init(entries) {
        super._init(true);
        this._caption = new St.Label({x_align: Clutter.ActorAlign.CENTER, y_align: Clutter.ActorAlign.CENTER});
        this.add_child(this._caption);
        this.entries = [];
        const mode = new Gio.Settings({schema_id: 'org.gnome.shell.window-switcher'}).get_enum('app-icon-mode');
        const edge = Shell.WindowTracker.get_default().get_window_app(edgeWindows()[0] ?? null);
        for (const e of entries) {
            let actor;
            if (e.window) {
                actor = new AltTab.WindowIcon(e.window, mode);
                const label = caption(e.title);
                actor.add_child(label);
                actor.label = label;
                e.window.connectObject('unmanaged', () => this._drop(e), this);
            } else {
                actor = new TabIcon(e.tab, edge);
            }
            this.addItem(actor, actor.label);
            this.entries.push(e);
        }
        this.connect('destroy', () => this.entries.forEach(e => e.window?.disconnectObject(this)));
    }

    _drop(entry) {
        const i = this.entries.indexOf(entry);
        if (i === -1)
            return;
        this.entries.splice(i, 1);
        this.removeItem(i);
    }

    // the full title of the selected one under the row, as GNOME's window switcher does
    vfunc_get_preferred_height(forWidth) {
        const [min, nat] = super.vfunc_get_preferred_height(forWidth);
        const gap = this.get_theme_node().get_padding(St.Side.BOTTOM);
        const [captionMin, captionNat] = this._caption.get_preferred_height(-1);
        return [min + captionMin + gap, nat + captionNat + gap];
    }

    vfunc_allocate(box) {
        const theme = this.get_theme_node();
        const inside = theme.get_content_box(box);
        const height = this._caption.height;
        const total = height + theme.get_padding(St.Side.BOTTOM);
        box.y2 -= total;
        super.vfunc_allocate(box);
        box.y2 += total;
        this.set_allocation(box);
        const c = new Clutter.ActorBox();
        c.x1 = inside.x1;
        c.x2 = inside.x2;
        c.y2 = inside.y2;
        c.y1 = c.y2 - height;
        this._caption.allocate(c);
    }

    highlight(i, outline) {
        super.highlight(i, outline);
        const e = this.entries[i];
        this._caption.set_text(e ? e.window?.get_title() ?? e.tab.title : '');
    }
});

const Switcher = GObject.registerClass(
class EdgeTabsSwitcher extends SwitcherPopup.SwitcherPopup {
    _init(entries, openTab, chosen) {
        super._init();
        this._openTab = openTab;
        this._chosen = chosen;
        this._wasShown = this._backwards = false;
        this._switcherList = new EntryList(entries);
        this._items = this._switcherList.entries;
    }

    show(backwards, binding, mask) {
        this._backwards = backwards;
        return super.show(backwards, binding, mask);
    }

    _showImmediately() {
        this._wasShown = true;
        super._showImmediately();
    }

    _keyPressHandler(key, action) {
        const A = Meta.KeyBindingAction;
        const rtl = Clutter.get_default_text_direction() === Clutter.TextDirection.RTL;
        if (action === A.SWITCH_APPLICATIONS || action === A.SWITCH_WINDOWS)
            this._select(this._next());
        else if (action === A.SWITCH_APPLICATIONS_BACKWARD || action === A.SWITCH_WINDOWS_BACKWARD)
            this._select(this._previous());
        else if (key === Clutter.KEY_Left)
            this._select(rtl ? this._next() : this._previous());
        else if (key === Clutter.KEY_Right)
            this._select(rtl ? this._previous() : this._next());
        else if (key === Clutter.KEY_w || key === Clutter.KEY_W || key === Clutter.KEY_F4)
            this._items[this._selectedIndex]?.window?.delete(global.get_current_time());
        else
            return Clutter.EVENT_PROPAGATE;
        return Clutter.EVENT_STOP;
    }

    _finish(time) {
        try {
            let e = this._items[this._selectedIndex];
            if (e && !this._wasShown)
                e = quickTarget(this._items, this._selectedIndex, this._backwards);
            this._chosen();                 // a choice still on its way is no longer wanted
            if (e?.window)
                Main.activateWindow(e.window);
            else if (e)
                this._openTab(e.tab);
        } finally {
            super._finish(time);            // whatever happens, the keyboard is given back
        }
    }
});

export default class EdgeTabsExtension extends Extension {
    enable() {
        this._settings = this.getSettings();
        this._profiles = new Map();     // host's bus name -> {tabs, watch, photos}
        this._requests = new Map();     // number -> pending activation
        this._last = 0;
        this._settings.connectObject('changed::previews', () => {
            if (!this._settings.get_boolean('previews')) {
                for (const p of this._profiles.values()) {
                    p.photos.clear();
                    p.tabs.forEach(t => (t.photo = null));
                }
            }
            // every host sends its list again, and learns from the answer what is wanted now
            Gio.DBus.session.emit_signal(null, PATH, NAME, 'Ready', null);
        }, this);

        this._dbus = Gio.DBusExportedObject.wrapJSObject(IFACE, {
            PublishAsync: ([json], invocation) => {
                this._store(invocation.get_sender(), json);
                invocation.return_value(new GLib.Variant('(b)', [this._settings.get_boolean('previews')]));
            },
            ActivatedAsync: ([n, title, ok], invocation) => {
                const r = this._requests.get(n);
                if (r && r.profile === invocation.get_sender())
                    ok ? r.arrived(title) : r.finish();
                invocation.return_value(null);
            },
        });
        this._dbus.export(Gio.DBus.session, PATH);

        // when each window was last in use, to put tabs and windows in one order. Kept on the window: it survives a
        // lock of the screen, which switches the extension off and on
        const mark = () => {
            const now = Date.now();
            if (this._focused)
                this._focused._edgeTabsUsed = now;
            this._focused = global.display.focus_window;
            if (this._focused)
                this._focused._edgeTabsUsed = now;
        };
        global.display.connectObject('notify::focus-window', mark, this);
        mark();

        for (const key of KEYS)
            Main.wm.setCustomKeybindingHandler(key, Shell.ActionMode.NORMAL, this._onKey.bind(this));

        Gio.DBus.session.emit_signal(null, PATH, NAME, 'Ready', null);
    }

    disable() {
        // the Edge is told to stop photographing: for good, or until the lock screen goes
        const locked = Main.sessionMode.isLocked || Main.sessionMode.currentMode === 'unlock-dialog';
        Gio.DBus.session.emit_signal(null, PATH, NAME, 'Stop', new GLib.Variant('(b)', [locked]));
        for (const key of KEYS)
            Main.wm.setCustomKeybindingHandler(key, Shell.ActionMode.NORMAL, Main.wm._startSwitcher.bind(Main.wm));
        this._popup?.destroy();
        forgetPictures();
        global.display.disconnectObject(this);
        this._settings.disconnectObject(this);
        this._cancel();
        for (const p of this._profiles.values())
            Gio.bus_unwatch_name(p.watch);
        this._profiles = this._requests = this._focused = this._settings = null;
        this._dbus.unexport();
        this._dbus = null;
    }

    _store(profile, json) {
        let tabs;
        try {
            tabs = sanitize(JSON.parse(json));
        } catch (e) {
            logError(e, 'edge-tabs-alt-tab: bad list');
            return;
        }
        let p = this._profiles.get(profile);
        if (!p) {
            // the host goes with its Edge: its tabs go with it
            p = {watch: Gio.bus_watch_name_on_connection(Gio.DBus.session, profile, Gio.BusNameWatcherFlags.NONE, null, () => {
                Gio.bus_unwatch_name(p.watch);
                this._profiles?.delete(profile);
            }), photos: new Map()};
            this._profiles.set(profile, p);
        }
        // the text of each preview is kept, and its pixels once the switcher has shown it; a tab that left takes both along
        const old = p.photos, want = this._settings.get_boolean('previews');
        p.photos = new Map();
        p.tabs = tabs.map(({preview, ...t}) => {
            let photo = null;
            if (want && preview) {
                photo = old.get(t.id)?.preview === preview ? old.get(t.id) : {preview, pixbuf: null};
                p.photos.set(t.id, photo);
            }
            return {...t, photo, profile};
        });
    }

    _cancel() {
        for (const r of [...this._requests.values()])
            r.finish();
    }

    _onKey(display, window, event, binding) {
        try {
            if (this._openSwitcher(binding))
                return;
        } catch (e) {
            logError(e, 'edge-tabs-alt-tab');
            this._popup?.destroy();
        }
        Main.wm._startSwitcher(display, window, event, binding);
    }

    _openSwitcher(binding) {
        if (!(binding.get_mask() & Clutter.ModifierType.MOD1_MASK))
            return false;               // Super+Tab stays as GNOME has it
        const tabs = [...this._profiles.values()].flatMap(p => p.tabs)
            .sort((a, b) => b.when - a.when).slice(0, this._settings.get_int('tabs'));
        if (!tabs.length || !edgeWindows().length)
            return false;
        const entries = merge(openWindows().map(w => ({window: w, title: w.get_title() ?? '', when: w._edgeTabsUsed ?? 0})),
            tabs.map(tab => ({tab, when: tab.when})));
        if (Main.wm._workspaceSwitcherPopup)
            Main.wm._workspaceSwitcherPopup.destroy();
        const popup = new Switcher(entries, tab => this._openTab(tab), () => this._cancel());
        this._popup = popup;
        popup.connect('destroy', () => {
            if (this._popup === popup)
                this._popup = null;
        });
        if (!popup.show(binding.is_reversed(), binding.get_name(), binding.get_mask()))
            popup.destroy();
        return true;
    }

    // The Edge switches the tab; the window to bring forward is the one that then carries the tab's title.
    _openTab(tab) {
        const n = ++this._last;
        // where the user is now: the window in use, and what has the focus in it (an attached dialog, the desktop)
        const inUse = [openWindows()[0], global.display.focus_window];
        const edges = edgeWindows().map(w => ({w, before: w.get_title() ?? '', changed: false}));
        let wanted = null, timer = 0;
        const finish = () => {
            if (!this._requests.delete(n))
                return;
            if (timer)
                GLib.source_remove(timer);
            timer = 0;
            edges.forEach(e => e.w.disconnectObject(request));
        };
        const attempt = last => {
            const focus = global.display.focus_window;
            if (focus && !inUse.includes(focus)) {  // the user has moved on meanwhile: the focus is not taken back
                finish();
                return;
            }
            if (wanted === null)
                return;
            const e = pickWindow(edges.map(x => ({...x, now: x.w.get_title() ?? ''})), wanted, tab.before, last);
            if (e) {
                finish();
                Main.activateWindow(e.w);
            }
        };
        const request = {profile: tab.profile, finish, arrived: title => {
            wanted = title;
            attempt(false);
        }};
        this._requests.set(n, request);
        for (const e of edges) {
            e.w.connectObject('notify::title', () => {
                e.changed = true;
                attempt(false);
            }, request);
        }
        timer = GLib.timeout_add(GLib.PRIORITY_DEFAULT, TITLE_WAIT, () => {
            timer = 0;
            attempt(true);
            finish();
            return GLib.SOURCE_REMOVE;
        });
        Gio.DBus.session.emit_signal(tab.profile, PATH, NAME, 'Activate', new GLib.Variant('(ui)', [n, tab.id]));
    }
}
