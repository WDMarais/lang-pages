// The Commons pick page: one script for every /draft/<name>/pick.html. The page names its
// set in <body data-pick="<name>">; everything else follows from that name:
//   /draft/<name>/pick.json              the items, in groups: {groups: [{zh, en, items:
//                                        [[key, word, en], …]}]}. key = the referent slug
//                                        (or a page-only key such as ctx-* / tale-*)
//   /data/.cache/<name>/candidates.json  data/commons-search.py's hits per key (thumbnails
//                                        shown straight from Commons; gitignored)
//   POST /draft/<name>/picks             the dev server → the inbox, <name>-picks.json
//   localStorage "<name>-picks"          so a reload resumes
// Per item: any number of taken (✓) photos and one ★ lead, or "none fit" plus a note.
// Taken photos with no ★ is a choice too ("taken, no lead": usable, but none stands alone
// for the word); data/fold-picks.py marks that referent leadWanted.
// The save ({saved, picks: {key: {lead, keep, none, note}}}) is what data/fold-picks.py
// reads. Styles: /shared/pick.css.
(() => {
const NAME = document.body.dataset.pick;
const STORE = `${NAME}-picks`;
const status = document.getElementById('status');
let GROUPS = [];

let picks = {};
try { picks = JSON.parse(localStorage.getItem(STORE) || '{}'); } catch { picks = {}; }
const pick = k => (picks[k] = picks[k] || {});
const state = (k, t) => (pick(k).lead === t ? 'lead' : (pick(k).keep || []).includes(t) ? 'keep' : '');

Promise.all([
  fetch(`/draft/${NAME}/pick.json`).then(r => r.json()),
  fetch(`/data/.cache/${NAME}/candidates.json`).then(r => (r.ok ? r.json() : {})).catch(() => ({})),
]).then(([cfg, cands]) => {
  GROUPS = cfg.groups.map(g => [g.zh, g.en, g.items]);
  const photos = k => {
    const cs = cands[k] || [];
    if (!cs.length) { return html`<div class="pk-empty">no candidates yet (data/commons-search.py)</div>`; }
    return html`<div class="pk-photos">${cs.map(c => html`<figure class="pk-ph ${state(k, c.title)}" data-k="${k}" data-t="${c.title}">
        <img src="${c.thumb}" alt="" loading="lazy"><button class="pk-star" title="make this the lead">★</button>
        <figcaption title="${c.title} · ${c.credit} · ${c.license}">${c.license} · <a href="${c.source}" target="_blank" rel="noopener">src</a> · ${c.title.replace(/^File:/, '')}</figcaption>
      </figure>`)}</div>`;
  };
  const row = ([k, word, en]) => html`<div class="pk-row" id="k-${k}">
    <div class="pk-head">${word}<small>${en}</small><span class="pk-key">${k}</span></div>
    ${photos(k)}
    <button class="pk-btn pk-none${pick(k).none ? ' on' : ''}" data-k="${k}">none fit</button>
    <input class="pk-note" data-k="${k}" placeholder="note (e.g. search for …)" value="${pick(k).note || ''}">
  </div>`;
  document.getElementById('jump').innerHTML = html`${GROUPS.map(([zh, en]) => html`<a href="#g-${en}">${zh}</a> `)}`;
  document.getElementById('rows').innerHTML = html`${GROUPS.map(([zh, en, items]) => html`<div class="pk-group" id="g-${en}">
    <h3>${zh} <span class="en">· ${en}</span></h3>${items.map(row)}</div>`)}`;
  count();
});

// An item is done once it has a ★ lead, taken photos with no lead ("taken, no lead"), or
// is marked "none fit"; the rest are listed as jump links under the bar and dotted in
// their row heads.
const leadless = k => !!picks[k] && !picks[k].lead && !picks[k].none && (picks[k].keep || []).length > 0;
function count() {
  const items = GROUPS.flatMap(g => g[2]);
  const todo = items.filter(([k]) => !(picks[k] && (picks[k].lead || picks[k].none || leadless(k))));
  const nolead = items.filter(([k]) => leadless(k)).length;
  status.textContent = `${items.length - todo.length} / ${items.length} picked` + (nolead ? ` (${nolead} taken, no lead)` : '');
  document.getElementById('todo').innerHTML = todo.length
    ? html`still to pick: ${todo.map(([k, word]) => html`<a href="#k-${k}">${word}</a> `)}`
    : 'all picked';
  items.forEach(([k]) => {
    const row = document.getElementById(`k-${k}`);
    row?.classList.toggle('todo', todo.some(t => t[0] === k));
    row?.classList.toggle('nolead', leadless(k));
  });
}

let timer = null;
function changed() {
  try { localStorage.setItem(STORE, JSON.stringify(picks)); } catch { /* private window */ }
  count();
  clearTimeout(timer);
  timer = setTimeout(save, 800);
}

function save() {
  fetch(`/draft/${NAME}/picks`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ saved: new Date().toISOString(), picks }),
  }).then(r => (r.ok ? r.json() : Promise.reject(r.status)))
    .then(j => { status.textContent = `saved → ${j.path}`; })
    .catch(e => { status.textContent = `not saved (${e}); kept in this browser`; });
}

function paint(k) {
  document.querySelectorAll(`#k-${CSS.escape(k)} .pk-ph`).forEach(x => { x.className = `pk-ph ${state(k, x.dataset.t)}`; });
  document.querySelector(`#k-${CSS.escape(k)} .pk-none`).classList.toggle('on', !!pick(k).none);
}

document.addEventListener('click', e => {
  if (e.target.closest('a')) { return; }
  // Two separate controls, as in a photo library: a tap on the photo takes it or drops it
  // (the lead too); the ★ button sets the lead (taking the photo if needed) or, on the
  // lead, clears it. Neither ever changes another photo.
  const star = e.target.closest('.pk-star');
  const ph = e.target.closest('.pk-ph');
  if (ph) {
    const k = ph.dataset.k, t = ph.dataset.t, p = pick(k);
    const s = state(k, t);
    p.keep = (p.keep || []).filter(x => x !== t);
    if (star) {
      if (s === 'lead') {                 // ★ on the lead: still taken, no longer the lead
        p.lead = null;
        p.keep.push(t);
      } else {                            // ★ elsewhere: the old lead stays taken
        if (p.lead) { p.keep.push(p.lead); }
        p.lead = t;
      }
    } else if (s === '') {
      p.keep.push(t);
    } else if (s === 'lead') {
      p.lead = null;                      // dropped (keep already filtered)
    }
    p.none = false;
    paint(k);
    changed();
    return;
  }
  const none = e.target.closest('.pk-none');
  if (none) {
    const p = pick(none.dataset.k);
    p.none = !p.none;
    if (p.none) { p.lead = null; p.keep = []; }
    paint(none.dataset.k);
    changed();
    return;
  }
  if (e.target.id === 'save') { save(); }
});
document.addEventListener('input', e => {
  const n = e.target.closest('.pk-note');
  if (n) { pick(n.dataset.k).note = n.value; changed(); }
});
})();
