// SPDX-License-Identifier: GPL-2.0-or-later
// The decisions of the switcher, with no GNOME in them.

// What comes from D-Bus: anything malformed is dropped, sizes are bounded.
export function sanitize(list) {
    if (!Array.isArray(list))
        throw new Error('not a list');
    return list.slice(0, 20).filter(t => t && Number.isInteger(t.id) && typeof t.title === 'string').map(t => ({
        id: t.id,
        title: t.title.slice(0, 300),
        before: typeof t.before === 'string' ? t.before : '',
        when: Number(t.when) || 0,
        icon: typeof t.icon === 'string' && t.icon.length < 100000 ? t.icon : '',
        preview: typeof t.preview === 'string' && t.preview.length < 200000 ? t.preview : '',
    }));
}

// Windows in GNOME's own order (most recent first), tabs newest first. The window in use and the one before it stay
// first and second, so a quick Alt+Tab goes to the previous window as always; after them, by time of last use.
export function merge(windows, tabs) {
    const out = windows.slice(0, 2);
    let w = 2, t = 0;
    while (w < windows.length || t < tabs.length) {
        if (t >= tabs.length || (w < windows.length && windows[w].when >= tabs[t].when))
            out.push(windows[w++]);
        else
            out.push(tabs[t++]);
    }
    return out;
}

// "Title - Profile - Microsoft Edge", "Title and 3 more pages - ...", and the same in other languages
export function titleMatches(windowTitle, tabTitle) {
    return tabTitle !== '' && windowTitle.startsWith(tabTitle) &&
        /^($| [-—] | \S+( \S+)? \d+ )/.test(windowTitle.slice(tabTitle.length));
}

// Which Edge window holds the tab just chosen. windows: [{before, now, changed}], most recent first. With several windows
// showing the same title: the one that had the tab's neighbour on screen (before), else the one whose title changed.
export function pickWindow(windows, title, before, last) {
    const right = windows.filter(w => titleMatches(w.now, title));
    const neighbours = right.filter(w => titleMatches(w.before, before));
    const found = neighbours.find(w => w.changed) ?? right.find(w => w.changed) ?? neighbours[0];
    if (found)
        return found;
    // Nothing seen to change yet: a window that already showed this title is not proof, the right one may still be on its
    // way. Only when time is up; and with nothing to go by, no window at all. The tab's title may also change as it opens
    // ("Chat" becomes "(1) Chat"): the window that had its neighbour and did change comes first.
    return last ? windows.find(w => w.changed && titleMatches(w.before, before)) ?? right[0] ??
        windows.find(w => titleMatches(w.before, before)) : undefined;
}

// A tap so quick that the switcher was never on screen goes to a window, never to a tab: the previous one (backwards,
// the least recent one, as GNOME does). With one window, it stays there.
export function quickTarget(entries, i, backwards) {
    if (entries[i].window)
        return entries[i];
    const windows = entries.filter(e => e.window);
    return backwards ? windows.at(-1) : windows[1] ?? windows[0];
}
