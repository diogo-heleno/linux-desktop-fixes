// Changing this file on a computer that already has the extension: give it a NEW NAME and the manifest a HIGHER VERSION, both.
// With the same name the old code keeps running, even under a new version; with a new name under a lower version nothing of it
// runs at all (measured on Edge 159). That also goes for undoing: old code comes back only under a higher version.
// Tells the GNOME half which tabs are behind the one on screen, newest first, and brings one to the front when asked.
// Nothing goes to disk: the times live in storage.session (memory), the link is native messaging (no network port).
// Previews: the Edge only lets the tab on screen be photographed, so each one is the last time you saw it. They are
// kept in this worker's memory only, never logged, and go with the tab or with the page that was in it.
const HOST = 'io.github.linux_desktop_fixes.edge_tabs';
const MAX_TABS = 20;                    // the GNOME side shows as many as its setting says, up to this
let port = null, pending = 0;
const icons = new Map();                // pageUrl|favIconUrl -> base64 PNG
const WIDTH = 320;                      // of a preview, in pixels
const previews = new Map();             // tabId -> {url, data: base64 JPEG}
const changes = new Map();              // windowId -> how many times its tab on screen changed
const waiting = new Set();              // windows waiting to be photographed
let wantPreviews = false;               // only what the GNOME half says (its setting); until then, nothing is taken
let noPhoto = [];                       // sites never photographed, from the host (banks, mail, sign-in pages)
let sent = new Map();                   // tabId -> the preview the host already has: only what changed is sent
let taking = false, inFront = chrome.windows.WINDOW_ID_NONE;

const pause = ms => new Promise(r => setTimeout(r, ms));

async function base64(blob) {
    const bytes = new Uint8Array(await blob.arrayBuffer());
    let s = '';
    for (let i = 0; i < bytes.length; i += 0x8000)
        s += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
    return btoa(s);
}

// "bank.example" is that host and what is under it; "login." a host that begins so; "/signin" a path (or #route) with that in it
function excluded(address) {
    let u;
    try {
        // blob:, view-source: and filesystem: carry the address of the page inside them
        u = new URL(address.replace(/^((blob|view-source|filesystem):)+/i, ''));
    } catch {
        return true;
    }
    if (!u.hostname)        // no site to check against the list: not photographed
        return true;
    const host = u.hostname.replace(/\.$/, ''), path = (u.pathname + u.hash).toLowerCase();
    return noPhoto.some(r => r.startsWith('/') ? path.includes(r)
        : r.endsWith('.') ? host.startsWith(r)
            : host === r || host.endsWith('.' + r));
}

async function take(windowId) {
    // only browser windows: a web app in a window of its own has no tabs to show, so nothing of it is taken
    if ((await chrome.windows.get(windowId)).type !== 'normal')
        return;
    const onScreen = async () => (await chrome.tabs.query({active: true, windowId}))[0];
    const count = changes.get(windowId);
    const before = await onScreen();
    if (!wantPreviews || !before || before.incognito || before.status !== 'complete' || excluded(before.url))
        return;
    let photo;
    try {
        photo = await chrome.tabs.captureVisibleTab(windowId, {format: 'jpeg', quality: 80});
    } catch {
        return;         // a page the Edge does not let be photographed (edge://, the store): it keeps its icon
    }
    // the picture is of whatever was on screen: only kept if that is still the same tab, with the same page
    const after = await onScreen();
    if (!wantPreviews || !after || after.id !== before.id || after.url !== before.url || changes.get(windowId) !== count)
        return;
    const image = await createImageBitmap(await (await fetch(photo)).blob(), {resizeWidth: WIDTH, resizeQuality: 'medium'});
    const canvas = new OffscreenCanvas(image.width, image.height);
    canvas.getContext('2d').drawImage(image, 0, 0);
    image.close();
    const data = await base64(await canvas.convertToBlob({type: 'image/jpeg', quality: 0.7}));
    // the work above takes a moment: the tab may be gone, on another page, or nothing wanted any more
    const still = await chrome.tabs.get(before.id).catch(() => null);
    if (!wantPreviews || !still || still.url !== before.url || excluded(still.url))
        return;
    if (previews.get(before.id)?.data !== data) {
        previews.set(before.id, {url: before.url, data});
        publish();
    }
}

async function photograph(windowId) {
    if (!wantPreviews || windowId === undefined || windowId === chrome.windows.WINDOW_ID_NONE)
        return;
    waiting.add(windowId);
    if (taking)
        return;
    taking = true;
    try {
        while (waiting.size) {
            const [w] = waiting;
            waiting.delete(w);
            try {
                await take(w);
            } catch (e) {
                console.warn('preview', e.name);        // never the message: it can carry the address of the page
            }
            await pause(600);                           // the Edge allows two captures a second
        }
    } finally {
        taking = false;
    }
}

// a moment for the page to be drawn: at once, the picture could still be of the tab before
const soon = windowId => setTimeout(() => photograph(windowId), 400);

// keep: only stop taking them (the screen is locked); otherwise the ones kept go too
async function setPreviews(want, keep = false) {
    if (!want) {
        wantPreviews = false;
        waiting.clear();
        if (!keep && previews.size) {
            previews.clear();
            publish();
        }
        return;
    }
    if (wantPreviews)
        return;
    wantPreviews = true;
    for (const t of await chrome.tabs.query({active: true, windowType: 'normal'}))
        photograph(t.windowId);
}

// {seen: {tabId: ms when it was last on screen}, active: {windowId: tabId}}
const state = chrome.storage.session.get({seen: {}, active: {}}).then(async e => {
    for (const t of await chrome.tabs.query({active: true}))
        e.active[t.windowId] = t.id;
    return e;
});

async function icon(tab) {
    const key = tab.url + '|' + tab.favIconUrl;
    if (icons.has(key))
        return icons.get(key);
    let b64 = '';
    try {
        const u = new URL(chrome.runtime.getURL('/_favicon/'));
        u.searchParams.set('pageUrl', tab.url);
        u.searchParams.set('size', '64');
        const data = new Uint8Array(await (await fetch(u)).arrayBuffer());
        b64 = btoa(String.fromCharCode(...data));
    } catch (e) {
        console.warn('favicon', e.name);
    }
    if (icons.size > 200)
        icons.clear();
    if (tab.favIconUrl)                 // without one yet it is the generic globe: ask again later
        icons.set(key, b64);
    return b64;
}

async function list() {
    const {seen} = await state;
    const all = (await chrome.tabs.query({windowType: 'normal'})).filter(t => !t.incognito);
    const onScreen = new Map(all.filter(t => t.active).map(t => [t.windowId, t.title]));
    const when = t => Math.max(seen[t.id] ?? 0, t.lastAccessed ?? 0);
    // the tab on screen in each window is that window in Alt+Tab, so it is not listed again
    const behind = all.filter(t => !t.active).sort((a, b) => when(b) - when(a)).slice(0, MAX_TABS);
    return Promise.all(behind.map(async t => ({
        id: t.id, title: t.title || t.url, before: onScreen.get(t.windowId) ?? '',
        when: Math.round(when(t)), icon: await icon(t),
        preview: previews.get(t.id)?.url === t.url && !excluded(t.url) ? previews.get(t.id).data : '',
    })));
}

function publish() {
    if (pending)
        return;
    pending = setTimeout(async () => {
        pending = 0;
        try {
            const tabs = await list();
            const now = new Map(tabs.map(t => [t.id, t.preview]));
            port?.postMessage({tabs: tabs.map(({preview, ...t}) => sent.get(t.id) === preview ? t : {...t, preview})});
            sent = now;
        } catch (e) {
            console.warn('list of tabs', e.name);   // the next change sends it again
        }
    }, 100);
}

async function mark(windowId, tabId) {
    changes.set(windowId, (changes.get(windowId) ?? 0) + 1);
    soon(windowId);
    const e = await state;
    const previous = e.active[windowId];
    if (previous !== undefined && previous !== tabId)
        e.seen[previous] = Date.now();          // used until this moment, not only since it was chosen
    e.active[windowId] = tabId;
    e.seen[tabId] = Date.now();
    await chrome.storage.session.set(e);
    publish();
}

async function activate({activate: tabId, request}) {
    try {
        const t = await chrome.tabs.update(tabId, {active: true});
        port?.postMessage({done: request, ok: true, title: t.title || t.url});
    } catch (e) {
        console.warn('activate', e.name);
        port?.postMessage({done: request, ok: false, title: ''});
        publish();
    }
}

function connect() {
    if (port)
        return;
    port = chrome.runtime.connectNative(HOST);
    sent = new Map();
    port.onMessage.addListener(m => {
        if (m.activate !== undefined)
            activate(m);
        else {
            if (m.noPhoto !== undefined) {
                noPhoto = m.noPhoto;
                for (const [id, f] of previews) {
                    if (excluded(f.url))
                        previews.delete(id);
                }
                publish();
            }
            if (m.previews !== undefined)
                setPreviews(m.previews, m.keep);
        }
    });
    port.onDisconnect.addListener(() => {
        // the host is missing or died: the alarm below tries again, Alt+Tab stays GNOME's own meanwhile
        console.warn('native host', chrome.runtime.lastError?.message);
        port = null;
        setPreviews(false);      // nobody to show them to: none are kept
    });
    publish();
}

chrome.tabs.onActivated.addListener(({windowId, tabId}) => mark(windowId, tabId));
chrome.tabs.onUpdated.addListener((id, change, tab) => {
    if (change.url !== undefined && previews.get(id)?.url !== change.url)
        previews.delete(id);                  // another page: the picture of the one before goes
    if (change.status === 'complete' && tab.active)
        soon(tab.windowId);
    if (change.title !== undefined || change.favIconUrl !== undefined || change.status === 'complete')
        publish();
});
for (const ev of [chrome.tabs.onRemoved, chrome.tabs.onCreated, chrome.tabs.onAttached, chrome.tabs.onDetached,
    chrome.tabs.onReplaced])
    ev.addListener(publish);
chrome.tabs.onRemoved.addListener(id => previews.delete(id));
chrome.tabs.onReplaced.addListener((_new, id) => previews.delete(id));
chrome.windows.onFocusChanged.addListener(w => {
    photograph(inFront);                        // the window you leave, as you left it
    inFront = w;
    photograph(w);
});
// what you see changes without any event (scrolling, typing): the window in front is taken again now and then
setInterval(async () => {
    if (!wantPreviews)
        return;
    const w = await chrome.windows.getLastFocused();
    if (w.focused)
        photograph(w.id);
}, 5000);
chrome.alarms.create('connect', {periodInMinutes: 0.5});
chrome.alarms.onAlarm.addListener(connect);
chrome.runtime.onStartup.addListener(connect);
chrome.runtime.onInstalled.addListener(connect);
connect();
