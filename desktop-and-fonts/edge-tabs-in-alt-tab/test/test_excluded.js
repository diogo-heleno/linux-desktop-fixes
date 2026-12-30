// node test_excluded.js: the rule of which addresses are never photographed, as written in the Edge script.
const fs = require('fs');
const path = require('path');

const src = fs.readFileSync(path.join(__dirname, '..', 'extension', 'background.js'), 'utf8');
const start = src.indexOf('function excluded(');
const excluded = new Function('noPhoto', src.slice(start, src.indexOf('\n}\n', start) + 2) + 'return excluded;')(
    ['bank.example', 'login.', '/password', '/signin', '/in%c3%adcio', '/in%c3%8dcio']);

const cases = [
    ['https://bank.example/', true], ['https://online.bank.example/x', true], ['https://BANK.EXAMPLE./x', true],
    ['https://xbank.example/', false], ['https://bank.example.com/', false], ['https://login.example.com/', true],
    ['https://example.com/login.', false], ['https://example.com/a/password', true], ['https://example.com/app#/signin', true],
    ['https://example.com/', false], ['blob:https://www.bank.example/9f1c', true], ['view-source:https://www.bank.example/x', true],
    ['filesystem:https://www.bank.example/temporary/a', true], ['view-source:blob:https://bank.example/1', true],
    ['blob:https://example.com/1', false], ['file:///home/x/statement.pdf', true], ['data:text/html,x', true],
    ['https://example.com/início', true], ['https://example.com/a/Início', true], ['https://example.com/INÍCIO', true],
    ['not an address', true], ['', true],
];
const wrong = cases.filter(([u, want]) => excluded(u) !== want);
for (const [u, want] of wrong)
    console.log(`FAIL ${u}: expected ${want}`);
console.log(wrong.length ? `${wrong.length} FAILURES` : 'excluded(): all good');
process.exit(wrong.length ? 1 : 0);
