// The draft gallery: a set of items, each with candidate images sorted into tiers (keep /
// sentence / pool / drop) with a ★ lead, captions and private notes. One script for every
// set; the page's <body data-set> picks the set config (SETS, at the bottom), which holds
// what is particular to the set: its ids and URLs, its storage keys, the header of an item
// page and its language toggle. The notes keep the key `radicals` for every set (it names
// the items; Kangxi came first). The first set, and the reference for the comments below,
// is Kangxi (/draft/kangxi/ and /draft/kangxi/<n>/), behind the owner login.
//
// Kangxi: the index renders the 214-tile grid, a numbered page renders
// that radical, deliberately sparse — stroke animation, one language's sound (中 by
// default, 日 on the toggle), and the imported gallery by tier (keep / sentence /
// pool). English only on asking: the E toggle.
//
// Edit mode (✎, or the E key) is the same page with controls: per image a tier
// (keep / sentence / pool / drop), the lead star, a caption per language (the line
// saying why it fits), a private note and tags. Annotations layer over the import:
// notes.json is the committed base, this browser's edits sit on top in localStorage.
// Save hands the merged notes to the dev server's review inbox (~/.lang-pages/inbox/,
// outside the repo; a download where there's no such route); after review,
// data/draft-notes.py merges them into notes.json, stamped `merged`. On load the page
// sheds local edits the base already says, and — once the base carries this browser's
// last save stamp — every edit that save held, so a reviewer's override can't be undone
// by a stale local layer.
//
// Data (root-absolute, so any page depth works):
//   /draft/kangxi/gallery.json   data/kangxi-import.py output (gated; never hand-edit)
//   /draft/kangxi/notes.json     committed annotations, keyed radical → image id
//   /kangxi/kangxi.json          the public 214-card deck: readings, audio keys

(() => {
const esc = s => String(s ?? '').replace(/[&<>"']/g,
  c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const safeUrl = u => (/^https?:\/\//i.test(u || '') ? u : '');
const getJSON = u => fetch(u).then(r => { if (!r.ok) { throw new Error(`${u}: ${r.status}`); } return r.json(); });
// Browser storage is a convenience: unavailable just means nothing remembered.
const store = {
  get(k, d) { try { const v = localStorage.getItem(k); return v === null ? d : JSON.parse(v); } catch { return d; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch { return false; } },
  del(k) { try { localStorage.removeItem(k); } catch { /* nothing stored */ } },
};

// ── annotations ──
// Shape (notes.json, the localStorage layer and Save alike):
//   {version: 1, radicals: {"85": {lead: id, note, ceiling, images: {id: {tier, caption: {cn, jp, en}, note, tags}}}}}
// The radical-level note and the per-image notes are private: shown in edit mode only.
// `ceiling: "sentence"` marks a radical no stand-alone picture can carry (辰 morning, 香
// fragrance): its best tier is the sentence image, so having no touchstone is not a gap.
// Keyed by radical first: the same image (same content hash) can sit under two radicals.
const TIERS = ['keep', 'sentence', 'pool', 'drop'];
// The ★ lead is one image of the top tier — a touchstone, or a sentence image under a
// sentence ceiling — never a tier of its own. Mirrored in referents-from-draft.py (lead_ok).
const leadOk = (tier, ceiling) => tier === 'keep' || (ceiling === 'sentence' && tier === 'sentence');
const TIER_KEY = { keep: 'K', sentence: 'S', pool: 'P', drop: '✕' };
// Set at the bottom, from the page's set: its config, URL base and storage keys.
let SET = null, KX = '', LOCAL = '', SAVED = '';
// An image's URL: its gallery `file` is relative to the set's base, unless it is absolute.
const imgSrc = im => (im.file.startsWith('/') ? im.file : KX + im.file);
const emptyNotes = () => ({ version: 1, radicals: {} });

// Field-level overlay: a later layer's value wins, an emptied one ('' / []) included,
// so clearing a committed caption locally clears it (prune drops the empty on save).
function mergeNotes(...layers) {
  const out = emptyNotes();
  layers.forEach(src => Object.entries((src && src.radicals) || {}).forEach(([n, r]) => {
    const o = out.radicals[n] || (out.radicals[n] = { images: {} });
    if (r.lead !== undefined) { o.lead = r.lead; }
    if (r.note !== undefined) { o.note = r.note; }
    if (r.ceiling !== undefined) { o.ceiling = r.ceiling; }
    Object.entries(r.images || {}).forEach(([id, a]) => {
      const prev = o.images[id] || {};
      o.images[id] = { ...prev, ...a, caption: { ...prev.caption, ...a.caption } };
    });
  }));
  return out;
}

// What gets saved: only what differs from the import, empties dropped, trimmed.
function prune(notes, byNum) {
  const out = emptyNotes();
  Object.entries(notes.radicals).forEach(([n, r]) => {
    const imported = {};
    ((byNum[n] && byNum[n].images) || []).forEach(im => (imported[im.id] = im.tier));
    const images = {};
    Object.entries(r.images || {}).forEach(([id, a]) => {
      const x = {};
      if (a.tier && a.tier !== imported[id]) { x.tier = a.tier; }
      const cap = Object.entries(a.caption || {}).filter(([, v]) => v && v.trim()).map(([k, v]) => [k, v.trim()]);
      if (cap.length) { x.caption = Object.fromEntries(cap); }
      if (a.note && a.note.trim()) { x.note = a.note.trim(); }
      if (a.tags && a.tags.length) { x.tags = a.tags; }
      if (Object.keys(x).length) { images[id] = x; }
    });
    const o = {};
    if (r.lead) { o.lead = r.lead; }
    if (r.note && r.note.trim()) { o.note = r.note.trim(); }
    if (r.ceiling) { o.ceiling = r.ceiling; }
    if (Object.keys(images).length) { o.images = images; }
    if (Object.keys(o).length) { out.radicals[n] = o; }
  });
  return out;
}

// A radical as annotated: each image carries its effective tier + its annotation, and
// the lead is the starred image, else the first image of the radical's top tier (the
// touchstones, or the sentence images under a sentence ceiling), else the first kept one.
function effective(r, notes) {
  if (!r) { return null; }
  const rn = notes.radicals[r.num] || {}, ann = rn.images || {};
  const images = r.images.map(im => {
    const a = ann[im.id] || {};
    return { ...im, tier: a.tier || im.tier, ann: { caption: a.caption || {}, note: a.note || '', tags: a.tags || [] } };
  });
  const live = images.filter(im => im.tier !== 'drop');
  const starred = live.find(im => im.id === rn.lead) || null;
  const ceiling = rn.ceiling || '', top = ceiling === 'sentence' ? 'sentence' : 'keep';
  const lead = starred || live.find(im => im.tier === top) || live.find(im => im.tier === 'keep') || live[0] || null;
  return { ...r, images, lead, starred, note: rn.note || '', ceiling };
}

const localEdits = L => Object.values(L.radicals).reduce(
  (k, r) => k + Object.keys(r.images || {}).length + (r.lead !== undefined) + (r.note !== undefined) + (r.ceiling !== undefined), 0);

// The local layer minus every field `ref` already says (an absent tier in `ref` falls
// back to the import's, when byNum is given). What's left is what this browser adds.
function dropMatching(local, ref, byNum) {
  const out = emptyNotes(), same = (a, b) => (a || '') === (b || '');
  Object.entries(local.radicals).forEach(([n, r]) => {
    const b = (ref.radicals || {})[n] || {}, bi = b.images || {}, imported = {};
    ((byNum && byNum[n] && byNum[n].images) || []).forEach(im => (imported[im.id] = im.tier));
    const o = {}, images = {};
    ['lead', 'note', 'ceiling'].forEach(f => { if (r[f] !== undefined && !same(r[f], b[f])) { o[f] = r[f]; } });
    Object.entries(r.images || {}).forEach(([id, a]) => {
      const p = bi[id] || {}, x = {};
      if (a.tier !== undefined && a.tier !== (p.tier || imported[id])) { x.tier = a.tier; }
      const cap = Object.entries(a.caption || {}).filter(([k, v]) => !same(v, (p.caption || {})[k]));
      if (cap.length) { x.caption = Object.fromEntries(cap); }
      if (a.note !== undefined && !same(a.note, p.note)) { x.note = a.note; }
      if (a.tags !== undefined && JSON.stringify(a.tags || []) !== JSON.stringify(p.tags || [])) { x.tags = a.tags; }
      if (Object.keys(x).length) { images[id] = x; }
    });
    if (Object.keys(images).length) { o.images = images; }
    if (Object.keys(o).length) { out.radicals[n] = o; }
  });
  return out;
}

// This browser's last Save: its stamp + the local layer it held.
function reconcile(D) {
  const snap = store.get(SAVED, null);
  let L = D.local;
  if (snap && snap.stamp && D.base.merged === snap.stamp) {
    L = dropMatching(L, snap.local || emptyNotes());
    store.del(SAVED);
  }
  L = dropMatching(L, D.base, D.byNum);
  if (localEdits(L)) { store.set(LOCAL, L); } else { store.del(LOCAL); }
  return L;
}

function loadAll() {
  const notes = fetch(KX + 'notes.json').then(r => (r.ok ? r.json() : emptyNotes())).catch(emptyNotes);
  return Promise.all([getJSON(KX + 'gallery.json'), SET.extra(), notes])
    .then(([gal, extra, base]) => {
      const byNum = {};
      gal.radicals.forEach(r => (byNum[r.num] = r));
      const D = { byNum, extra, base, local: store.get(LOCAL, emptyNotes()) };
      D.local = reconcile(D);
      D.notes = mergeNotes(D.base, D.local);
      return D;
    });
}

// One image's annotation changed: write it to the local layer and re-derive the merge.
function annotate(D, n, id, patch) {
  const r = D.local.radicals[n] || (D.local.radicals[n] = { images: {} });
  const a = (r.images || (r.images = {}))[id] || (r.images[id] = {});
  Object.assign(a, patch, patch.caption ? { caption: { ...a.caption, ...patch.caption } } : {});
  store.set(LOCAL, D.local);
  D.notes = mergeNotes(D.base, D.local);
}
// A radical-level field (lead, note, ceiling).
function setRadical(D, n, patch) {
  Object.assign(D.local.radicals[n] || (D.local.radicals[n] = { images: {} }), patch);
  store.set(LOCAL, D.local);
  D.notes = mergeNotes(D.base, D.local);
}

// ── edit mode + its toolbar (save / import / clear) ──
const isEditing = () => store.get(`${SET.store}:edit`, false) === true;

function editCount(D) {
  const k = localEdits(D.local), snap = store.get(SAVED, null);
  const saved = snap && JSON.stringify(snap.local) === JSON.stringify(D.local)
    ? ` · saved for review ${new Date(snap.stamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}`
    : k ? ' · unsaved' : '';
  return `✎ editing · ${k} local edit${k === 1 ? '' : 's'}${saved}`;
}

function toolbar(D) {
  const k = localEdits(D.local);
  return `<div class="kx-tools"><span class="kx-tools-l">${editCount(D)}</span>
    <button data-tool="save" title="hand the notes over for review (~/.lang-pages/inbox/${SET.saveName}; a download on the live site)">Save</button>
    <button data-tool="import">Import</button>
    <button data-tool="clear"${k ? '' : ' disabled'}>Clear local</button>
    <input type="file" accept="application/json,.json" hidden></div>`;
}

function wireTools(D, host, redraw) {
  const q = s => host.querySelector(s);
  if (!q('.kx-tools')) { return; }
  // The merged notes (pruned to what differs from the import) plus the save stamp and the base they
  // were built on, so the merge can tell when notes.json moved underneath.
  q('[data-tool="save"]').onclick = () => {
    const stamp = new Date().toISOString();
    const body = JSON.stringify({ ...prune(D.notes, D.byNum), saved: stamp, base: D.base }, null, 2) + '\n';
    const done = () => { store.set(SAVED, { stamp, local: D.local }); redraw(); };
    fetch(KX + 'notes', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body })
      .then(r => { if (!r.ok) { throw new Error(r.status); } done(); })
      .catch(() => {
        const a = Object.assign(document.createElement('a'),
          { href: URL.createObjectURL(new Blob([body], { type: 'application/json' })), download: SET.saveName });
        a.click();
        URL.revokeObjectURL(a.href);
        done();
      });
  };
  const file = q('input[type="file"]');
  q('[data-tool="import"]').onclick = () => file.click();
  file.onchange = () => {
    const f = file.files[0];
    if (!f) { return; }
    f.text().then(t => {
      const j = JSON.parse(t);
      if (!j || typeof j.radicals !== 'object') { throw new Error('no "radicals" object'); }
      D.local = mergeNotes(D.local, j);
      store.set(LOCAL, D.local);
      D.notes = mergeNotes(D.base, D.local);
      redraw();
    }).catch(err => alert(`Import failed: ${err.message}`));
  };
  q('[data-tool="clear"]').onclick = () => {
    if (!confirm('Discard this browser\'s local edits?')) { return; }
    D.local = emptyNotes();
    store.del(LOCAL);
    D.notes = mergeNotes(D.base, D.local);
    redraw();
  };
}

// ── index: the grid of every item ──
function renderIndex(D) {
  const host = document.getElementById('kx');
  const draw = () => {
    const tiles = [];
    for (const n of SET.ids(D)) {
      const r = effective(D.byNum[n], D.notes), im = r && r.lead;
      const [k, s, p] = ['keep', 'sentence', 'pool'].map(t => (r ? r.images.filter(x => x.tier === t).length : 0));
      const { glyph, num } = SET.label(D, n, D.byNum[n]);
      tiles.push(`<a class="kx-tile" href="${SET.itemUrl(n)}">
        <div class="kx-thumb">${im ? `<img loading="lazy" src="${esc(imgSrc(im))}" alt="">` : `<span class="kx-thumb-g">${esc(glyph)}</span>`}</div>
        <div class="kx-cap"><span class="kx-g">${esc(glyph)}</span>
          <span class="kx-cnt" title="touchstones · sentence · pool">${r ? `${k}·${s}·${p}` : '—'}</span>${r && r.ceiling
            ? '<span class="kx-ceil-mark" title="ceiling: sentence — no touchstone by design">句</span>' : ''}<span class="kx-num">${esc(num)}</span></div></a>`);
    }
    host.innerHTML = (isEditing() ? toolbar(D) : '') + `<div class="kx-grid">${tiles.join('')}</div>`;
    wireTools(D, host, draw);
  };
  draw();
  document.addEventListener('keydown', e => {
    if (e.target.closest('input, textarea') || e.ctrlKey || e.metaKey || e.altKey) { return; }
    if (e.key === 'e') { store.set(`${SET.store}:edit`, !isEditing()); draw(); }
  });
}

// ── one item ──
// One language at a time, from the set's toggle. The choice is a per-viewer convenience,
// so storage failing just means the set's default.
const getLang = () => {
  try { const l = localStorage.getItem(`${SET.store}:lang`); return l in SET.langs ? l : SET.defaultLang; } catch { return SET.defaultLang; }
};
const setLang = l => { try { localStorage.setItem(`${SET.store}:lang`, l); } catch { /* per-viewer only */ } };

// Kangxi: Chinese by default; Japanese, or English on asking.
const KX_LANGS = {
  cn: { tag: '中', key: 'cnAudioKey', bank: '/audio/cn/' },
  jp: { tag: '日', key: 'jpAudioKey', bank: '/audio/jp/' },
  en: { tag: 'E' },
};

function sound(c, glyph, lang, meaning, n) {
  if (lang === 'en') {
    return `<span class="kx-rr">${esc(meaning || '—')}</span><span class="kx-num">Kangxi ${n}</span>`;
  }
  const v = c[lang], L = KX_LANGS[lang];
  const src = c[L.key] ? `${L.bank}${c[L.key]}.mp3` : '';
  if (!v || !(v.reading || src)) { return '<span class="kx-rr kx-none">—</span>'; }
  // The name only when it isn't the glyph itself (a radical form named by its parent).
  return `${v.name && v.name !== glyph ? `<span class="kx-rname">${esc(v.name)}</span>` : ''}
    ${v.reading ? `<span class="kx-rr">${esc(v.reading)}</span>` : ''}
    ${src ? `<button class="vplay kx-play" data-src="${esc(src)}" aria-label="play">▶</button>` : ''}`;
}

// Each tier's name and what it promises, said once above it, in the toggled language.
// `drop` is only ever shown in edit mode.
const KX_TIER_TEXT = {
  keep: {
    cn: ['部首图', '整张图就是这个部首。'],
    jp: ['部首図', '写真全体がこの部首。'],
    en: ['Touchstones', 'The whole picture is the radical.'],
  },
  sentence: {
    cn: ['例句图', '部首出现在场景中，一句话说明为何合适。'],
    jp: ['例文図', '場面の中の部首。一文で理由を示す。'],
    en: ['Sentence images', 'The radical in a scene — a short line says why it fits.'],
  },
  pool: {
    cn: ['图库', '未整理。'],
    jp: ['候補', '未整理。'],
    en: ['Pool', 'Unsorted candidates.'],
  },
  drop: {
    cn: ['弃用', '不在页面上显示。'],
    jp: ['不採用', 'ページには表示しない。'],
    en: ['Dropped', 'Hidden from the page.'],
  },
};

// The radical-level ceiling choices: '' = a touchstone is possible (the default).
const CEILINGS = [['', 'touchstone'], ['sentence', 'sentence only']];

// ★ solid = starred lead; faint = the lead by default (first touchstone), not yet chosen.
function tierButtons(im, R) {
  const star = im === R.starred ? ' on' : im === R.lead ? ' auto' : '';
  return `<button class="kx-star${star}" data-act="lead" title="lead (L)">★</button>`
    + TIERS.map((t, i) => `<button data-act="${t}" class="${im.tier === t ? 'on' : ''}" title="${t} (${i + 1})">${TIER_KEY[t]}</button>`).join('');
}

function cell(im, k, R, S) {
  const cap = im.ann.caption[S.lang];
  const marks = S.edit ? `<div class="kx-bar">${tierButtons(im, R)}
    ${im.ann.tags.length ? `<span class="kx-has" title="${esc(im.ann.tags.join(', '))}">#${im.ann.tags.length}</span>` : ''}</div>
    <textarea class="kx-inote" data-id="${esc(im.id)}" rows="2" placeholder="注 note on this image">${esc(im.ann.note)}</textarea>` : '';
  return `<figure class="kx-cell" data-id="${esc(im.id)}">
    <button class="kx-img" data-k="${k}" title="${esc(im.title)}"><img loading="lazy" src="${esc(imgSrc(im))}" alt="${esc(im.title)}"></button>
    ${marks}${cap ? `<figcaption>${esc(cap)}</figcaption>` : ''}</figure>`;
}

// The tier sections; also fills S.order, the display order the lightbox steps through.
function gallery(R, S) {
  S.order = [];
  if (!R || !R.images.length) { return '<p class="kx-empty">No images yet.</p>'; }
  // Under a sentence ceiling the sentence images lead the page; touchstones, if any, follow.
  const order = R.ceiling === 'sentence' ? ['sentence', 'keep', 'pool', 'drop'] : TIERS;
  return order.filter(t => S.edit || t !== 'drop').map(t => {
    let list = R.images.filter(im => im.tier === t);
    if (list.includes(R.lead)) { list = [R.lead, ...list.filter(im => im !== R.lead)]; }
    if (!list.length) { return ''; }
    const start = S.order.length;
    S.order.push(...list);
    const [name, note] = SET.tierText[t][S.lang];
    const body = `<p class="kx-tnote">${note}</p>
      <div class="kx-gal">${list.map((im, j) => cell(im, start + j, R, S)).join('')}</div>`;
    const head = `<span class="kx-tname">${name}</span> <span class="kx-n">${list.length}</span>`;
    // The pool is the least curated tier: folded by default so the page stays at-a-glance —
    // unless it is all there is (no touchstones or sentence images yet), then it opens.
    const bare = !R.images.some(im => im.tier === 'keep' || im.tier === 'sentence');
    return t === 'pool' || t === 'drop'
      ? `<details class="kx-tier kx-${t}"${(S.open[t] ?? (t === 'pool' && bare)) ? ' open' : ''} data-tier="${t}"><summary><h2>${head}</h2></summary>${body}</details>`
      : `<section class="kx-tier kx-${t}"><h2>${head}</h2>${body}</section>`;
  }).join('');
}

function renderRadical(D, n) {
  const r = D.byNum[n];
  const { glyph } = SET.label(D, n, r);
  document.title = SET.title(D, n);

  const ids = SET.ids(D), at = ids.indexOf(n);
  const prev = ids[(at - 1 + ids.length) % ids.length], next = ids[(at + 1) % ids.length];
  const pn = id => esc(SET.label(D, id, D.byNum[id]).num);
  const nav = edit => `<nav class="kx-nav">
    <a href="${SET.itemUrl(prev)}" rel="prev">← ${pn(prev)}</a>
    <span><a href="${KX}" class="kx-home">${SET.homeLabel}</a>${edit ? '<button class="kx-edit-tog" title="edit mode (E)">✎</button>' : ''}</span>
    <a href="${SET.itemUrl(next)}" rel="next">${pn(next)} →</a></nav>`;

  const S = { lang: getLang(), edit: isEditing(), order: [], open: {}, at: null };
  const toggle = Object.entries(SET.langs).map(([k, L]) =>
    `<button class="kx-tog" data-lang="${k}" aria-pressed="${k === S.lang}">${L.tag}</button>`).join('');
  document.getElementById('kx').innerHTML = nav(true) + `<section class="kx-hero">
    ${SET.hero(D, n, S.lang)}
    <div class="kx-toggle" role="group" aria-label="language">${toggle}</div></section>
    <div id="kx-tools"></div><div id="kx-rnote"></div><div id="kx-body"></div>` + nav(false);

  const body = document.getElementById('kx-body'), tools = document.getElementById('kx-tools');
  const rnote = document.getElementById('kx-rnote');
  const lb = document.getElementById('lb');
  let R = effective(r, D.notes);

  // Re-render everything below the hero; the stroke animation keeps running.
  const drawBody = () => {
    R = effective(r, D.notes);
    tools.innerHTML = S.edit ? toolbar(D) : '';
    wireTools(D, tools, draw);
    body.innerHTML = gallery(R, S);
    body.querySelectorAll('details[data-tier]').forEach(d => (d.ontoggle = () => (S.open[d.dataset.tier] = d.open)));
  };
  const draw = () => {
    document.body.classList.toggle('kx-editing', S.edit);
    drawBody();
    rnote.innerHTML = S.edit ? `<div class="kx-ceil" title="the best tier a picture can reach for this radical">ceiling
      ${CEILINGS.map(([v, label]) => `<button data-ceil="${v}" class="${R.ceiling === v ? 'on' : ''}">${label}</button>`).join('')}</div>
      <textarea class="kx-rnote" rows="3"
      placeholder="注 notes on ${esc(glyph)} (${SET.noun} ${pn(n)}) — private">${esc(R.note)}</textarea>` : '';
    if (lb.classList.contains('on')) { show(S.at); }
  };
  // Typing in a note box: save, refresh only the edit count (the box keeps its focus).
  const counted = () => { const l = tools.querySelector('.kx-tools-l'); if (l) { l.textContent = editCount(D); } };
  rnote.oninput = e => { setRadical(D, n, { note: e.target.value }); counted(); };
  rnote.onclick = e => {
    const b = e.target.closest('button[data-ceil]');
    if (!b) { return; }
    const ceiling = b.dataset.ceil;
    // Lifting a sentence ceiling unstars a sentence-tier ★: it can't lead a touchstone page.
    const unstar = R.starred && !leadOk(R.starred.tier, ceiling);
    setRadical(D, n, unstar ? { ceiling, lead: '' } : { ceiling });
    draw();
  };
  body.oninput = e => {
    if (e.target.classList.contains('kx-inote')) { annotate(D, n, e.target.dataset.id, { note: e.target.value }); counted(); }
  };

  // An edit: tier / lead buttons on a tile or in the lightbox.
  const act = (id, what) => {
    const starred = R.starred && R.starred.id === id;
    if (what === 'lead') {
      // Starring lifts the image to the top tier; it then sits first in that row.
      const im = R.images.find(x => x.id === id);
      if (!starred && im && !leadOk(im.tier, R.ceiling)) { annotate(D, n, id, { tier: R.ceiling === 'sentence' ? 'sentence' : 'keep' }); }
      setRadical(D, n, { lead: starred ? '' : id });
    } else {
      annotate(D, n, id, { tier: what });
      if (starred && !leadOk(what, R.ceiling)) { setRadical(D, n, { lead: '' }); }   // demoted off the top tier
    }
    draw();
  };
  body.onclick = e => {
    const b = e.target.closest('button');
    if (!b) { return; }
    if (b.dataset.act) { act(b.closest('.kx-cell').dataset.id, b.dataset.act); } else if (b.dataset.k) { show(S.order[+b.dataset.k].id); }
  };

  // ── lightbox: the image at full size + its attribution (+ the edit form) ──
  const show = id => {
    let k = S.order.findIndex(im => im.id === id);
    if (k < 0) { k = 0; }
    if (!S.order.length) { lb.classList.remove('on'); return; }
    const im = S.order[k], src = safeUrl(im.source);
    S.at = im.id;
    lb.querySelector('img').src = imgSrc(im);
    // Attribution only (CC BY needs it); the source's own descriptions stay off the page.
    const credit = `<div class="lb-credit">${esc(im.credit || 'unknown author')}
      · ${esc(im.license)}${src ? ` · <a href="${esc(src)}" target="_blank" rel="noopener">source ↗</a>` : ''}</div>`;
    const cap = im.ann.caption[S.lang];
    const form = S.edit ? `<div class="lb-edit">
      <div class="lb-acts">${tierButtons(im, R)}<span class="lb-pos">${k + 1} / ${S.order.length}</span></div>
      ${Object.entries(SET.langs).map(([l, L]) => `<label><span>${L.tag}</span>
        <input data-cap="${l}" value="${esc(im.ann.caption[l] || '')}" placeholder="caption — why it fits"></label>`).join('')}
      <label><span>注</span><textarea data-f="note" rows="2" placeholder="private note">${esc(im.ann.note)}</textarea></label>
      <label><span>#</span><input data-f="tags" value="${esc(im.ann.tags.join(', '))}" placeholder="tags, comma-separated"></label>
      </div>` : (cap ? `<div class="lb-caption">${esc(cap)}</div>` : '');
    lb.querySelector('.lb-cap').innerHTML = form + credit;
    lb.classList.add('on');
  };
  lb.onclick = e => {
    const b = e.target.closest('.lb-edit button');
    if (b) { act(S.at, b.dataset.act); return; }
    if (!e.target.closest('a, .lb-edit')) { lb.classList.remove('on'); }
  };
  // Typing saves as you go, into the local layer only; the gallery redraws on change.
  lb.oninput = e => {
    const f = e.target;
    if (f.dataset.cap) { annotate(D, n, S.at, { caption: { [f.dataset.cap]: f.value } }); }
    if (f.dataset.f === 'note') { annotate(D, n, S.at, { note: f.value }); }
    if (f.dataset.f === 'tags') { annotate(D, n, S.at, { tags: f.value.split(',').map(t => t.trim()).filter(Boolean) }); }
  };
  lb.onchange = drawBody;

  document.querySelector('.kx-toggle').onclick = e => {
    const b = e.target.closest('.kx-tog');
    if (!b) { return; }
    S.lang = b.dataset.lang;
    setLang(S.lang);
    if (SET.onLang) { SET.onLang(D, n, S.lang); }
    document.querySelectorAll('.kx-tog').forEach(x => x.setAttribute('aria-pressed', String(x === b)));
    draw();
  };
  const toggleEdit = () => { S.edit = !S.edit; store.set(`${SET.store}:edit`, S.edit); draw(); };
  document.querySelector('.kx-edit-tog').onclick = toggleEdit;

  document.addEventListener('keydown', e => {
    if (e.target.closest('input, textarea')) { if (e.key === 'Escape') { e.target.blur(); } return; }
    if (e.ctrlKey || e.metaKey || e.altKey) { return; }
    if (lb.classList.contains('on')) {
      const k = S.order.findIndex(im => im.id === S.at), len = S.order.length;
      if (e.key === 'Escape') { lb.classList.remove('on'); }
      if (e.key === 'ArrowRight') { show(S.order[(k + 1) % len].id); }
      if (e.key === 'ArrowLeft') { show(S.order[(k - 1 + len) % len].id); }
      if (S.edit && e.key >= '1' && e.key <= '4') { act(S.at, TIERS[+e.key - 1]); }
      if (S.edit && e.key.toLowerCase() === 'l') { act(S.at, 'lead'); }
      return;
    }
    if (e.key === 'ArrowLeft') { location.href = SET.itemUrl(prev); }
    if (e.key === 'ArrowRight') { location.href = SET.itemUrl(next); }
    if (e.key === 'e') { toggleEdit(); }
  });

  draw();
  if (SET.animate) { SET.animate(D, n); }
}

// ── changes: several radicals on one page, only the images the notes moved ──
// /draft/kangxi/?r=11,22,41-63 — for reviewing a tiering batch (data/draft-recs.py
// pre-fills notes.json) without paging radical by radical. Per radical: the ★ lead,
// then every image whose tier differs from the import or that carries a note, labelled
// "import → now" with the same tier buttons. Always in edit mode; Save is the usual one.
// The set shown is fixed at load, so an image set back to its import tier stays in view.
function renderChanges(D, nums) {
  store.set(`${SET.store}:edit`, true);
  document.body.classList.add('kx-editing');
  document.title = `changes · ${nums.map(n => SET.label(D, n, D.byNum[n]).num).join(' ')} · ${SET.draftName}`;
  const host = document.getElementById('kx');
  const shown = {};
  nums.forEach(n => {
    const r = D.byNum[n], R = effective(r, D.notes);
    if (!R) { return; }
    shown[n] = new Set(R.images.filter((im, i) => im.tier !== r.images[i].tier || im.ann.note || im === R.lead).map(im => im.id));
  });
  const draw = () => {
    const parts = nums.map(n => {
      const r = D.byNum[n];
      if (!r) { return `<section class="kx-tier"><h2>${esc(SET.label(D, n, r).num)}: not in the draft gallery</h2></section>`; }
      const R = effective(r, D.notes), set = shown[n];
      const cells = R.images.map((im, i) => ({ im, i, from: r.images[i].tier })).filter(x => set.has(x.im.id)).map(({ im, i, from }) => {
        const moved = from !== im.tier;
        return `<figure class="kx-cell" data-n="${n}" data-id="${esc(im.id)}">
          <a class="kx-img" href="${esc(imgSrc(im))}" target="_blank" title="${esc(im.title)}"><img loading="lazy" src="${esc(imgSrc(im))}" alt="${esc(im.title)}"></a>
          <div class="kx-chg">#${i + 1} ${moved ? `${esc(from)} → <b>${esc(im.tier)}</b>` : esc(im.tier)}</div>
          <div class="kx-bar">${tierButtons(im, R)}</div>
          <textarea class="kx-inote" data-n="${n}" data-id="${esc(im.id)}" rows="2" placeholder="注 note on this image">${esc(im.ann.note)}</textarea></figure>`;
      });
      const moved = R.images.filter((im, i) => im.tier !== r.images[i].tier).length;
      const lb = SET.label(D, n, r);
      return `<section class="kx-tier"><h2><a href="${SET.itemUrl(n)}" target="_blank">${esc(lb.glyph)} ${esc(lb.num)}</a>
        <span class="kx-n">${esc(lb.meaning || '')} · ${moved} moved of ${R.images.length} · ★ ${R.lead ? '#' + (R.images.indexOf(R.lead) + 1) : '—'}</span></h2>
        ${R.note ? `<p class="kx-tnote">${esc(R.note)}</p>` : ''}
        <div class="kx-gal">${cells.join('') || '<p class="kx-empty">nothing moved</p>'}</div></section>`;
    });
    host.innerHTML = toolbar(D) + parts.join('');
    wireTools(D, host, draw);
  };
  host.onclick = e => {
    const b = e.target.closest('.kx-bar button');
    if (!b) { return; }
    const cellEl = b.closest('.kx-cell'), n = SET.idOf(cellEl.dataset.n), id = cellEl.dataset.id, what = b.dataset.act;
    const R = effective(D.byNum[n], D.notes), starred = R.starred && R.starred.id === id;
    if (what === 'lead') {
      const im = R.images.find(x => x.id === id);
      if (!starred && im && !leadOk(im.tier, R.ceiling)) { annotate(D, n, id, { tier: R.ceiling === 'sentence' ? 'sentence' : 'keep' }); }
      setRadical(D, n, { lead: starred ? '' : id });
    } else {
      annotate(D, n, id, { tier: what });
      if (starred && !leadOk(what, R.ceiling)) { setRadical(D, n, { lead: '' }); }
    }
    draw();
  };
  host.oninput = e => {
    const f = e.target;
    if (f.classList.contains('kx-inote')) {
      annotate(D, SET.idOf(f.dataset.n), f.dataset.id, { note: f.value });
      const l = host.querySelector('.kx-tools-l');
      if (l) { l.textContent = editCount(D); }
    }
  };
  draw();
}

// ── the sets ──
// A set config:
//   base, store       URL prefix (pages, gallery.json, notes.json, image files); localStorage
//                     key prefix (<store>:notes, :saved, :edit, :lang)
//   saveName          the review-inbox / download file name for Save
//   draftName, noun, homeLabel   page chrome
//   ids(D), idOf(str), idFromPath(path), idsFromQuery(r), itemUrl(id)   item identity
//   extra()           a promise of the set's other data, kept as D.extra
//   label(D, id, r)   {glyph, num, meaning} for tiles, nav, titles and the changes view
//   title(D, id)      an item page's <title>
//   langs, defaultLang, tierText   the language toggle and each tier's heading in it
//   hero(D, id, lang) an item page's header HTML; onLang / animate optional
const SETS = {};

// Kangxi: 214 radicals by number; the header animates the glyph and plays its sound.
const kxCard = (D, n) => D.extra[n] || {};
const kxGlyph = (D, n) => { const r = D.byNum[n]; return (r && r.glyph) || kxCard(D, n).glyph || ''; };
const kxMeaning = (D, n) => { const r = D.byNum[n], c = kxCard(D, n); return (r && r.meaning) || (c.cn && c.cn.gloss) || ''; };
SETS.kangxi = {
  base: '/draft/kangxi/',
  store: 'kx',
  saveName: 'kangxi-notes.json',
  draftName: 'Kangxi draft',
  noun: 'radical',
  homeLabel: '部首',
  ids: () => Array.from({ length: 214 }, (_, i) => i + 1),
  idOf: v => +v,
  idFromPath: path => { const m = path.match(/\/(\d+)\/?$/); return m ? +m[1] : null; },
  idsFromQuery: want => want.split(',').flatMap(s => { const [a, b] = s.split('-').map(Number); return b ? Array.from({ length: b - a + 1 }, (_, i) => a + i) : [a]; }).filter(Boolean),
  itemUrl: n => `/draft/kangxi/${n}/`,
  // The public deck's cards by Kangxi number: readings and audio keys for the header.
  extra: () => getJSON('/kangxi/kangxi.json').then(deck => {
    const cards = {};
    deck.groups.forEach(g => g.cards.forEach(c => { if (c.kx) { cards[c.kx] = c; } }));
    return cards;
  }),
  label: (D, n, r) => ({ glyph: kxGlyph(D, n), num: n, meaning: (r && r.meaning) || '' }),
  title: (D, n) => `${kxGlyph(D, n) || '?'} · ${n} · Kangxi draft`,
  langs: KX_LANGS,
  defaultLang: 'cn',
  tierText: KX_TIER_TEXT,
  hero: (D, n, lang) => `<div class="kx-hw" data-char="${esc(kxGlyph(D, n) || '?')}"></div>
    <div class="kx-sound">${sound(kxCard(D, n), kxGlyph(D, n) || '?', lang, kxMeaning(D, n), n)}</div>`,
  onLang: (D, n, lang) => {
    document.querySelector('.kx-sound').innerHTML = sound(kxCard(D, n), kxGlyph(D, n) || '?', lang, kxMeaning(D, n), n);
  },
  animate: (D, n) => {
    const glyph = kxGlyph(D, n) || '?', hw = document.querySelector('.kx-hw');
    if (hw && typeof hzCreate === 'function' && kxCard(D, n).animated) {
      const w = hzCreate(hw, glyph, 200);
      const loop = () => w.animateCharacter({ onComplete: () => setTimeout(loop, 1600) });
      loop();
    } else if (hw) { hw.innerHTML = `<span class="kx-static">${esc(glyph)}</span>`; }
  },
};

// Atoms: one gallery per language deck, an item per anchor word (keyed by its audio key),
// in deck order. Generated by scripts/fetch-anchor-photos.py gallery; local only, since the
// photos aren't licence-checked. Item pages are ?item=<key> under the base, so no route.
const ATOMS_TIER_TEXT = {
  keep: ['Keep', 'Shown on the card after it turns.'],
  sentence: ['Sentence', 'Fits a sentence or scene, not the word alone.'],
  pool: ['Pool', 'Unsorted candidates.'],
  drop: ['Dropped', 'Never shown.'],
};
function atomsSet(lang, endonym) {
  const base = `/draft/atoms/${lang}/`;
  const tierText = Object.fromEntries(Object.entries(ATOMS_TIER_TEXT).map(([t, v]) => [t, { [lang]: v, en: v }]));
  const anchor = (D, k) => D.byNum[k] || {};
  return {
    base,
    store: `atoms-${lang}`,
    saveName: `atoms-${lang}-notes.json`,
    draftName: `${endonym} anchors`,
    noun: 'anchor',
    homeLabel: endonym,
    ids: D => D.extra.order,
    idOf: v => v,
    idFromPath: (path, search) => new URLSearchParams(search).get('item'),
    idsFromQuery: want => want.split(',').filter(Boolean),
    itemUrl: k => `${base}?item=${encodeURIComponent(k)}`,
    extra: () => getJSON(base + 'gallery.json').then(g => ({ order: g.radicals.map(r => r.num) })),
    label: (D, k, r) => ({ glyph: (r && r.glyph) || k, num: (r && r.letter) || k, meaning: (r && r.meaning) || '' }),
    title: (D, k) => `${anchor(D, k).glyph || k} · ${draftTitle(lang)}`,
    langs: { [lang]: { tag: endonym }, en: { tag: 'E' } },
    defaultLang: lang,
    tierText,
    hero: (D, k, l) => {
      const a = anchor(D, k);
      return `<div class="kx-hw"><span class="kx-static" lang="${lang}" dir="auto">${esc(a.glyph || k)}</span></div>
        <div class="kx-sound"><span class="kx-rname">${esc(a.letter || '')}</span>
        <span class="kx-rr">${esc(l === 'en' ? a.meaning || '' : a.translit || '')}</span>
        <span class="kx-rr">${esc(a.pic || '')}</span>
        <button class="vplay kx-play" data-src="/audio/${lang}/${esc(k)}.mp3" aria-label="play">▶</button></div>`;
    },
  };
}
const draftTitle = lang => `atoms ${lang} draft`;
SETS['atoms-ru'] = atomsSet('ru', 'рус');
SETS['atoms-ar'] = atomsSet('ar', 'عرب');

SET = SETS[document.body.dataset.set || 'kangxi'];
KX = SET.base;
LOCAL = `${SET.store}:notes`;
SAVED = `${SET.store}:saved`;
const itemId = SET.idFromPath(location.pathname, location.search);
const want = new URLSearchParams(location.search).get('r');
loadAll().then(D => {
  if (itemId !== null) { renderRadical(D, itemId); } else if (want) {
    renderChanges(D, SET.idsFromQuery(want));
  } else { renderIndex(D); }
}).catch(err => {
  document.getElementById('kx').innerHTML = `<p class="kx-empty">Could not load: ${esc(err.message)}</p>`;
});
})();
