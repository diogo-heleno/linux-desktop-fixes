// gjs -m test_order.js
import {merge, pickWindow, quickTarget, sanitize, titleMatches} from '../gnome-shell/edge-tabs-alt-tab@linux-desktop-fixes/order.js';

let failures = 0;
const same = (name, got, want) => {
    if (JSON.stringify(got) !== JSON.stringify(want)) {
        failures++;
        print(`FAIL ${name}: ${JSON.stringify(got)} != ${JSON.stringify(want)}`);
    }
};
const at = (n, when) => ({n, when});

same('the previous window stays second even with newer tabs',
    merge([at('w1', 100), at('w2', 10), at('w3', 5)], [at('a', 90), at('b', 7), at('c', 1)]).map(x => x.n),
    ['w1', 'w2', 'a', 'b', 'w3', 'c']);
same('title with profile', titleMatches('Mail - Personal - Microsoft Edge', 'Mail'), true);
same('title with more pages', titleMatches('Mail and 3 more pages - Personal - Microsoft Edge', 'Mail'), true);
same('the same in Spanish', titleMatches('Mail y 3 páginas más - Personal - Microsoft Edge', 'Mail'), true);
same('a longer title is another one', titleMatches('Mail merge - Microsoft Edge', 'Mail'), false);
const w = (before, now, changed) => ({before, now, changed});
same('two windows alike: the one that changed',
    pickWindow([w('X - E', 'X - E', false), w('Y - E', 'X - E', true)], 'X', 'Y').before, 'Y - E');
same('answer before the title changes: not the window already showing it',
    pickWindow([w('X - E', 'X - E', false), w('Y - E', 'Y - E', false)], 'X', 'Y', false), undefined);
same('nothing to go by: no window', pickWindow([w('Z - E', 'Z - E', false)], 'X', 'Y', true), undefined);
const win = n => ({window: n}), tab = {tab: 1};
same('quick tap, one window: stays', quickTarget([win('w1'), tab], 1, false).window, 'w1');
same('quick tap backwards: a window', quickTarget([win('w1'), win('w2'), tab], 2, true).window, 'w2');
same('bad entries dropped', sanitize([null, {id: 'x', title: 'a'}, {id: 1, title: 'b', icon: 5}]),
    [{id: 1, title: 'b', before: '', when: 0, icon: '', preview: ''}]);

print(failures ? `${failures} FAILURES` : 'order.js: all good');
imports.system.exit(failures ? 1 : 0);
