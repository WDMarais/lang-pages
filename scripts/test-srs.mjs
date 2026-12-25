// Tests for shared/srs-core.js and shared/events.js (node, no deps):
//   node scripts/test-srs.mjs
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import vm from 'node:vm';
import assert from 'node:assert/strict';

const root = new URL('..', import.meta.url).pathname;
const require = createRequire(import.meta.url);

// ts-fsrs UMD → a sandbox global, as in the browser
const sandbox = { console, Date, Math };
sandbox.self = sandbox;
sandbox.globalThis = sandbox;
vm.createContext(sandbox);
vm.runInContext(readFileSync(root + 'shared/vendor/ts-fsrs-6.0.0.umd.js', 'utf8'), sandbox);
const FSRS = sandbox.FSRS;
const S = require(root + 'shared/srs-core.js');
const f = S.scheduler(FSRS);

const deck = {
  items: ['a', 'b', 'c', 'd'].map((x) => ({
    id: `ru:letter:${x}`, faces: [`ru:letter:${x}#recognise`, `ru:letter:${x}#recall`],
  })),
};
const T0 = new Date(2026, 10, 23, 9, 0).getTime(); // local 09:00
const MIN = 60 * 1000;
const rev = (face, t, rating) => ({ id: face + t, t, kind: 'review', set: 'ru-letters', face, rating, ms_total: 4000 });
let n = 0;
function test(name, fn) {
  fn();
  n++;
  console.log('  ✓ ' + name);
}

test('empty log: first new item is next, budget caps new items', () => {
  const p = S.planDay(f, deck, {}, {}, T0, { newPerDay: 2 });
  assert.deepEqual(p.newItems, ['ru:letter:a', 'ru:letter:b']);
  assert.equal(p.next, 'ru:letter:a#recognise');
  assert.equal(p.due.length, 0);
});

test("a started item's other face waits until tomorrow", () => {
  const st = S.fold(FSRS, f, [rev('ru:letter:a#recognise', T0, 3)], 'ru-letters');
  const today = S.planDay(f, deck, st, {}, T0 + 5 * 1000, { newPerDay: 3 });
  assert.equal(today.next, 'ru:letter:b#recognise');
  assert.deepEqual(today.held, ['ru:letter:a#recall']);
  const tomorrow = S.planDay(f, deck, st, {}, T0 + 24 * 60 * MIN, { newPerDay: 3 });
  assert.deepEqual(tomorrow.held, []);
  assert.deepEqual(tomorrow.pending, ['ru:letter:a#recall']);
  // #recognise is still learning, so it is due too and goes first; #recall then waits again
  assert.equal(tomorrow.next, 'ru:letter:a#recognise');
});

test('a due face whose sibling was reviewed today waits; a relapse of the same face does not', () => {
  const day0 = [rev('ru:letter:a#recognise', T0, 3), rev('ru:letter:a#recall', T0 + 24 * 60 * MIN, 3)];
  const far = T0 + 60 * 24 * 60 * MIN; // both long due
  const st = S.fold(FSRS, f, [...day0, rev('ru:letter:a#recognise', far, 1)], 'ru-letters');
  const p = S.planDay(f, deck, st, {}, far + 30 * MIN, { newPerDay: 0 });
  assert.deepEqual(p.due, ['ru:letter:a#recognise']); // its own relearning step, not #recall
  assert.deepEqual(p.held, ['ru:letter:a#recall']);
});

test('known items are never introduced', () => {
  const p = S.planDay(f, deck, {}, { 'ru:letter:a': 'known' }, T0, { newPerDay: 2 });
  assert.deepEqual(p.newItems, ['ru:letter:b', 'ru:letter:c']);
});

test('replay is deterministic and order-independent of the input list', () => {
  const ev = [rev('ru:letter:a#recognise', T0, 3), rev('ru:letter:a#recognise', T0 + 10 * MIN, 3)];
  const s1 = S.fold(FSRS, f, ev, 'ru-letters');
  const s2 = S.fold(FSRS, f, ev.slice().reverse(), 'ru-letters');
  assert.equal(s1['ru:letter:a#recognise'].card.due.getTime(), s2['ru:letter:a#recognise'].card.due.getTime());
  assert.equal(s1['ru:letter:a#recognise'].reviews, 2);
  assert.equal(s1['ru:letter:a#recognise'].ms, 8000);
});

test('items introduced today use up the new budget', () => {
  const ev = [rev('ru:letter:a#recognise', T0, 3), rev('ru:letter:b#recognise', T0 + MIN, 3)];
  const st = S.fold(FSRS, f, ev, 'ru-letters');
  const p = S.planDay(f, deck, st, {}, T0 + 2 * MIN, { newPerDay: 2 });
  assert.equal(p.introducedToday, 2);
  assert.deepEqual(p.newItems, []);
});

test('Again puts a face back within the learn-ahead window, then due', () => {
  const ev = [rev('ru:letter:a#recognise', T0, 1), rev('ru:letter:a#recall', T0, 3)];
  const st = S.fold(FSRS, f, ev, 'ru-letters');
  const soon = S.planDay(f, deck, st, {}, T0 + 10 * 1000, { newPerDay: 0 });
  assert.equal(soon.due.length, 0);
  assert.equal(soon.next, 'ru:letter:a#recognise'); // learn-ahead
  const later = S.planDay(f, deck, st, {}, T0 + 30 * MIN, { newPerDay: 0 });
  assert.equal(later.due[0], 'ru:letter:a#recognise');
});

test('due faces come least-recalled first', () => {
  const ev = [
    rev('ru:letter:a#recognise', T0, 4), // easy: long interval
    rev('ru:letter:b#recognise', T0, 3),
  ];
  const st = S.fold(FSRS, f, ev, 'ru-letters');
  const far = T0 + 60 * 24 * 60 * MIN;
  const p = S.planDay(f, deck, st, {}, far, { newPerDay: 0 });
  assert.deepEqual(p.due, ['ru:letter:b#recognise', 'ru:letter:a#recognise']);
});

test('the day starts at 04:00 local', () => {
  const late = new Date(2026, 10, 24, 2, 0).getTime();
  assert.equal(S.dayStart(late), new Date(2026, 10, 23, 4, 0).getTime());
});

// The review-load options (cfg.leech / maxLoad / priority, scheduler retention): opt-in,
// so everything above runs without them.
const DAY = 24 * 60 * MIN;
const met = (item, t) => ({ id: 'met' + item + t, t, kind: 'met', set: 'ru-letters', item });

test('retention: a lower target gives longer intervals', () => {
  const lo = S.scheduler(FSRS, { retention: 0.8 });
  const card = FSRS.createEmptyCard(new Date(T0));
  const g = (s) => s.next(s.next(card, new Date(T0), 3).card, new Date(T0 + DAY), 3).card.scheduled_days;
  assert.ok(g(lo) > g(f), `${g(lo)} > ${g(f)}`);
});

// a face taken to Review, then failed n times on later days
function stumbled(face, n) {
  const ev = [rev(face, T0, 3), rev(face, T0 + DAY, 3)];
  for (let i = 0; i < n; i++) {
    ev.push(rev(face, T0 + (40 + 10 * i) * DAY, 1));
  }
  return ev;
}

test('leech: stumbles past learning take a face out; meeting the item brings it back', () => {
  const face = 'ru:letter:a#recognise';
  const learnOnly = S.fold(FSRS, f, [rev(face, T0, 1), rev(face, T0 + MIN, 1), rev(face, T0 + 2 * MIN, 1)], 'ru-letters');
  assert.equal(learnOnly[face].stumbles, 0); // first-learning misses don't count
  const ev = stumbled(face, 3);
  const st = S.fold(FSRS, f, ev, 'ru-letters');
  assert.equal(st[face].stumbles, 3);
  const later = T0 + 100 * DAY;
  const p = S.planDay(f, deck, st, {}, later, { newPerDay: 0, leech: 3 });
  assert.deepEqual(p.leeches, [face]);
  assert.ok(!p.due.includes(face));
  assert.ok(S.planDay(f, deck, st, {}, later, { newPerDay: 0 }).due.includes(face)); // without cfg.leech: as before
  const back = S.fold(FSRS, f, [...ev, met('ru:letter:a', T0 + 90 * DAY)], 'ru-letters');
  assert.equal(back[face].stumbles, 0);
  assert.deepEqual(S.planDay(f, deck, back, {}, later, { newPerDay: 0, leech: 3 }).leeches, []);
});

test('maxLoad: tomorrow\'s forecast cuts new items', () => {
  const ev = deck.items.slice(0, 2).map((it, i) => rev(it.faces[0], T0 + i * MIN, 3));
  const st = S.fold(FSRS, f, ev, 'ru-letters');
  const free = S.planDay(f, deck, st, {}, T0 + 5 * MIN, { newPerDay: 5 });
  const tight = S.planDay(f, deck, st, {}, T0 + 5 * MIN, { newPerDay: 5, maxLoad: 4 });
  assert.equal(tight.forecast, 2);
  assert.equal(free.newLeft, 3);
  assert.equal(tight.newLeft, 1);
  assert.equal(tight.throttled, true);
  assert.equal(free.throttled, false);
});

test('priority: met items are introduced first, then deck order', () => {
  const p = S.planDay(f, deck, {}, {}, T0, { newPerDay: 3, priority: ['ru:letter:d', 'ru:letter:c'] });
  assert.deepEqual(p.newItems, ['ru:letter:d', 'ru:letter:c', 'ru:letter:a']);
  assert.equal(p.next, 'ru:letter:d#recognise');
});

test('knownItems: passed again a day later, leeches excluded', () => {
  const one = { items: [{ id: 'x', faces: ['x#r'] }, { id: 'y', faces: ['y#r'] }] };
  const day0 = [rev('x#r', T0, 3), rev('y#r', T0, 3), rev('y#r', T0 + 10 * MIN, 3)];
  assert.deepEqual(S.knownItems(FSRS, one, S.fold(FSRS, f, day0, 'ru-letters')), []); // one sitting is not enough
  const st = S.fold(FSRS, f, [...day0, rev('x#r', T0 + DAY, 3)], 'ru-letters');
  assert.deepEqual(S.knownItems(FSRS, one, st), ['x']);
  assert.deepEqual(S.knownItems(FSRS, one, st, ['x#r']), []);
});

test('learning steps: Good waits a day; a lapse after graduating relearns in 10m', () => {
  const g1 = f.next(FSRS.createEmptyCard(new Date(T0)), new Date(T0), 3).card;
  assert.equal(g1.due.getTime() - T0, DAY);
  const g2 = f.next(g1, new Date(T0 + DAY), 3).card;
  const lapse = f.next(g2, new Date(T0 + 40 * DAY), 1).card;
  assert.equal(lapse.state, FSRS.State.Relearning);
  assert.equal(lapse.due.getTime() - (T0 + 40 * DAY), 10 * MIN);
});

// events.js with a fake localStorage
const store = {};
const win = {
  localStorage: { getItem: (k) => store[k] ?? null, setItem: (k, v) => { store[k] = v; } },
  Date, Math, JSON, Set, Array, Error,
};
win.window = win;
vm.createContext(win);
vm.runInContext(readFileSync(root + 'shared/events.js', 'utf8'), win);
const L = win.LPEvents;

test('events: append, marks, export/import dedupes', () => {
  L.append('mark', { set: 'ru-letters', item: 'ru:letter:a', status: 'known' });
  L.append('mark', { set: 'ru-letters', item: 'ru:letter:b', status: 'learning' });
  L.append('mark', { set: 'ru-letters', item: 'ru:letter:b', status: null });
  assert.deepEqual({ ...L.marks('ru-letters') }, { 'ru:letter:a': 'known' });
  const dump = L.exportJSON();
  assert.equal(L.importJSON(dump), 0);
  assert.equal(L.all().length, 3);
  assert.equal(L.persistent, true);
});

// srs/plan.js, as the browser loads it: ts-fsrs, the core, the log, then the planner
const pstore = {};
const pw = {
  localStorage: { getItem: (k) => pstore[k] ?? null, setItem: (k, v) => { pstore[k] = v; } },
  console, Date, Math, JSON, Set, Map, Array, Error, Object, Number, String, Infinity,
};
pw.window = pw;
pw.self = pw;
pw.globalThis = pw;
vm.createContext(pw);
for (const file of ['shared/vendor/ts-fsrs-6.0.0.umd.js', 'shared/srs-core.js', 'shared/events.js', 'srs/plan.js']) {
  vm.runInContext(readFileSync(root + file, 'utf8'), pw);
}
const P = pw.LPPlan;
const PL = pw.LPEvents;
const plain = (x) => JSON.parse(JSON.stringify(x)); // values from the sandbox's realm
const word = (w) => ({ id: `w:${w}`, kind: 'word', text: w, faces: [`w:${w}#read`], photos: [] });
const chong = { set: 'cn-chong', lang: 'cn', title: '虫', page: '/chong/', items: [word('蜂'), word('蚂蚁')] };
const hk = { set: 'cn-hk', lang: 'cn', title: '空洞骑士', page: null, items: [word('蜂'), word('骨钉')] };
const logReview = (set, face, t) => {
  const e = { id: `${set}${face}${t}`, t, kind: 'review', set, face, rating: 3, ms_total: 3000 };
  pstore['lp-events-v1'] = JSON.stringify([...JSON.parse(pstore['lp-events-v1'] || '[]'), e]);
};

test('word decks of one language share one memory; letters and other languages do not', () => {
  logReview('cn-chong', 'w:蜂#read', T0);
  logReview('ru-letters', 'w:骨钉#read', T0); // same id, other family: not counted
  logReview('jp-mushi', 'w:蚂蚁#read', T0); // same id, other language: not counted
  const { state, plan } = P.words(hk, T0 + 2 * DAY);
  assert.deepEqual(Object.keys(state), ['w:蜂#read']);
  assert.deepEqual(plan.due, ['w:蜂#read']); // learned in 虫, due in the HK deck
  assert.deepEqual(plan.newItems, ['w:骨钉']); // 蜂 is not new here
});

test('the retention setting is shared across a language\'s word decks', () => {
  PL.append('setting', { set: 'cn-chong', key: 'retention', value: 0.85 });
  assert.equal(P.retention(P.wordScope('cn')), 0.85);
  assert.equal(P.retention('ru-letters'), 0.9);
});

test('mix: each item once with its home deck; reviews only, no new words', () => {
  const m = P.mix([chong, hk]);
  assert.deepEqual(plain(m.items.map((it) => [it.id, it.home.set])),
    [['w:蜂', 'cn-chong'], ['w:蚂蚁', 'cn-chong'], ['w:骨钉', 'cn-hk']]);
  const { plan } = P.words(m, T0 + 2 * DAY);
  assert.deepEqual(plain(plan.newItems), []);
  assert.equal(plan.next, 'w:蜂#read');
});

test('a linking sentence waits until at most one of its other-deck words is unknown', () => {
  pstore['lp-events-v1'] = '[]';
  const sent = { id: 's:x', kind: 'sentence', text: '蜗牛蜘蛛壳', faces: ['s:x#hear'], photos: [],
    words: ['w:壳'], others: ['w:蜗牛', 'w:蜘蛛'] };
  const ke = { set: 'cn-ke', lang: 'cn', title: '壳', page: null, items: [word('壳'), sent] };
  // 壳 known (reviewed over two weeks); neither other-deck word met: two unknown, waits
  for (const t of [T0, T0 + DAY, T0 + 4 * DAY, T0 + 14 * DAY]) {
    logReview('cn-ke', 'w:壳#read', t);
  }
  const at = T0 + 40 * DAY;
  const open = () => P.words(ke, at).plan.newItems.includes('s:x');
  assert.equal(open(), false);
  // 蜘蛛 learned in the 虫 deck: one gap left, so it opens (i+1)
  for (const t of [T0, T0 + DAY, T0 + 4 * DAY, T0 + 14 * DAY]) {
    logReview('cn-chong', 'w:蜘蛛#read', t);
  }
  assert.equal(open(), true);
});

console.log(`srs: ${n} test(s) passed`);
