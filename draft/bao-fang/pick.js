// /draft/bao-fang/pick.html: pick Commons photos for /bao-fang/. Candidates come from
// data/commons-search.py on data/bao-fang-photos.json (thumbnails straight from Commons);
// per item one ★ lead and any number of ✓ keeps. Picks POST to /draft/bao-fang/picks (dev
// server → the inbox, bao-fang-picks.json) and are kept in localStorage so a reload resumes.
// A copy of /draft/chong/pick.js with its own GROUPS and paths.
(() => {
// [group, en, [[key, word, en], …]]: key = the referent slug
const GROUPS = [
  ['菜', 'dishes', [['mapo-tofu', '麻婆豆腐', 'mapo tofu'], ['kung-pao-chicken', '宫保鸡丁', 'kung pao chicken']]],
  ['饭店里', 'in the restaurant', [['waiter', '服务员', 'waiter / waitress'], ['business-dinner', '跟客户吃饭', 'dinner with clients'],
    ['noisy-restaurant', '吵', 'a loud, crowded hall']]],
];
const STORE = 'bao-fang-picks';
const status = document.getElementById('status');

let picks = {};
try { picks = JSON.parse(localStorage.getItem(STORE) || '{}'); } catch { picks = {}; }
const pick = k => (picks[k] = picks[k] || {});
const state = (k, t) => (pick(k).lead === t ? 'lead' : (pick(k).keep || []).includes(t) ? 'keep' : '');

fetch('/data/.cache/bao-fang/candidates.json').then(r => (r.ok ? r.json() : {})).catch(() => ({})).then(cands => {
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

// An item is done once it has a ★ lead or is marked "none fit"; the rest are listed as
// jump links under the bar and dotted in their row heads.
function count() {
  const items = GROUPS.flatMap(g => g[2]);
  const todo = items.filter(([k]) => !(picks[k] && (picks[k].lead || picks[k].none)));
  status.textContent = `${items.length - todo.length} / ${items.length} picked`;
  document.getElementById('todo').innerHTML = todo.length
    ? html`still to pick: ${todo.map(([k, word]) => html`<a href="#k-${k}">${word}</a> `)}`
    : 'all picked';
  items.forEach(([k]) => document.getElementById(`k-${k}`)?.classList.toggle('todo', todo.some(t => t[0] === k)));
}

let timer = null;
function changed() {
  try { localStorage.setItem(STORE, JSON.stringify(picks)); } catch { /* private window */ }
  count();
  clearTimeout(timer);
  timer = setTimeout(save, 800);
}

function save() {
  fetch('/draft/bao-fang/picks', {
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
