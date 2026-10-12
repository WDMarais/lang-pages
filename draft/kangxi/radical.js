// Draft Kangxi pages (/draft/kangxi/ and /draft/kangxi/<n>/), behind the owner login.
// One script for both: the index renders the 214-tile grid, a numbered page renders
// that radical — lead image, stroke animation, readings, characters it builds, and
// the imported gallery by tier (keep / sentence / pool). Read-only for now; the
// annotation mode layers on top of the same render.
//
// Data (root-absolute, so any page depth works):
//   /draft/kangxi/gallery.json   data/kangxi-import.py output (gated)
//   /kangxi/kangxi.json          the public 214-card deck: readings, audio keys
//   /data/edges.json             composes edges → "characters that contain it"

(() => {
const KX = '/draft/kangxi/';
const TIER_LABEL = {
  keep: ['Touchstones', '部首图'],
  sentence: ['Sentence images', '例句图'],
  pool: ['Pool', '图库'],
};
const esc = s => String(s ?? '').replace(/[&<>"']/g,
  c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
// Commons descriptions arrive as HTML; show their text only.
const plain = s => { const d = document.createElement('div'); d.innerHTML = s || ''; return d.textContent.trim(); };
const safeUrl = u => (/^https?:\/\//i.test(u || '') ? u : '');
const getJSON = u => fetch(u).then(r => { if (!r.ok) { throw new Error(`${u}: ${r.status}`); } return r.json(); });

function loadAll() {
  return Promise.all([getJSON(KX + 'gallery.json'), getJSON('/kangxi/kangxi.json')])
    .then(([gal, deck]) => {
      const byNum = {};
      gal.radicals.forEach(r => (byNum[r.num] = r));
      const cards = {};
      deck.groups.forEach(g => g.cards.forEach(c => { if (c.kx) { cards[c.kx] = c; } }));
      return { byNum, cards };
    });
}

const lead = r => (r && r.images.find(im => im.tier === 'keep')) || (r && r.images[0]) || null;
const counts = r => ['keep', 'sentence', 'pool'].map(t => (r ? r.images.filter(im => im.tier === t).length : 0));

// ── index: the 214-tile grid ──
function renderIndex(D) {
  const host = document.getElementById('kx');
  const tiles = [];
  for (let n = 1; n <= 214; n++) {
    const r = D.byNum[n], c = D.cards[n] || {}, im = lead(r), [k, s, p] = counts(r);
    const glyph = (r && r.glyph) || c.glyph || '';
    const meaning = (r && r.meaning) || (c.cn && c.cn.gloss) || '';
    tiles.push(`<a class="kx-tile" href="${KX}${n}/">
      <div class="kx-thumb">${im ? `<img loading="lazy" src="${KX}${esc(im.file)}" alt="">` : `<span class="kx-thumb-g">${esc(glyph)}</span>`}</div>
      <div class="kx-cap"><span class="kx-g">${esc(glyph)}</span><span class="kx-num">${n}</span>
        <span class="kx-mean">${esc(meaning)}</span>
        <span class="kx-cnt" title="keep · sentence · pool">${r ? `${k}·${s}·${p}` : 'no images'}</span></div></a>`);
  }
  host.innerHTML = `<div class="kx-grid">${tiles.join('')}</div>`;
}

// ── one radical ──
function readingRow(tag, cls, v, key, bank) {
  if (!v) { return ''; }
  const src = key ? `${bank}${key}.mp3` : '';
  return `<div class="kx-read ${cls}"><span class="kx-lang">${tag}</span>
    <span class="kx-rname">${esc(v.name)}</span>${v.reading ? `<span class="kx-rr">${esc(v.reading)}</span>` : ''}
    ${src ? `<button class="vplay kx-play" data-src="${esc(src)}" aria-label="play">▶</button>` : ''}
    ${v.extra ? `<div class="kx-extra">${esc(v.extra)}</div>` : ''}</div>`;
}

function tile(im, i) {
  return `<button class="kx-img" data-i="${i}" title="${esc(im.title)}">
    <img loading="lazy" src="${KX}${esc(im.file)}" alt="${esc(im.title)}"></button>`;
}

function renderRadical(D, n, contains) {
  const r = D.byNum[n], c = D.cards[n] || {};
  const glyph = (r && r.glyph) || c.glyph || '?';
  const meaning = (r && r.meaning) || (c.cn && c.cn.gloss) || '';
  const images = r ? r.images : [];
  const im = lead(r);
  document.title = `${glyph} · ${n} · Kangxi draft`;

  const prev = n > 1 ? n - 1 : 214, next = n < 214 ? n + 1 : 1;
  const nav = `<nav class="kx-nav">
    <a href="${KX}${prev}/" rel="prev">← ${prev}</a>
    <a href="${KX}" class="kx-home">部首 · all 214</a>
    <a href="${KX}${next}/" rel="next">${next} →</a></nav>`;

  const hero = `<section class="kx-hero">
    <div class="kx-lead">${im ? `<button class="kx-img kx-lead-img" data-i="${images.indexOf(im)}">
      <img src="${KX}${esc(im.file)}" alt="${esc(im.title)}"></button>` : `<div class="kx-nolead">${esc(glyph)}</div>`}</div>
    <div class="kx-id">
      <div class="kx-hw" data-char="${esc(glyph)}"></div>
      <div class="kx-meta">No. ${n} ·<span class="kx-trad">${esc(meaning)}</span></div>
      ${readingRow('中', 'kx-cn', c.cn, c.cnAudioKey, '/audio/cn/')}
      ${readingRow('日', 'kx-jp', c.jp, c.jpAudioKey, '/audio/jp/')}
      ${contains.length ? `<div class="kx-contains"><span class="kx-lang">例</span>
        ${contains.map(g => `<a href="/glyph/#${encodeURIComponent(g)}">${esc(g)}</a>`).join('')}</div>` : ''}
    </div></section>`;

  const sections = ['keep', 'sentence', 'pool'].map(t => {
    const list = images.map((x, i) => [x, i]).filter(([x]) => x.tier === t);
    if (!list.length) { return ''; }
    const [en, zh] = TIER_LABEL[t];
    const body = `<div class="kx-gal">${list.map(([x, i]) => tile(x, i)).join('')}</div>`;
    const head = `<span class="zh">${zh}</span> ${en} <span class="kx-n">${list.length}</span>`;
    // The pool is the least curated tier: folded by default so the page stays at-a-glance.
    return t === 'pool'
      ? `<details class="kx-tier"><summary><h2>${head}</h2></summary>${body}</details>`
      : `<section class="kx-tier"><h2>${head}</h2>${body}</section>`;
  }).join('');

  document.getElementById('kx').innerHTML = nav + hero
    + (images.length ? sections : `<p class="kx-empty">No images imported for this radical yet.</p>`) + nav;

  wireLightbox(images);
  const hw = document.querySelector('.kx-hw');
  if (hw && typeof hzCreate === 'function' && c.animated) {
    const w = hzCreate(hw, glyph, 170);
    const loop = () => w.animateCharacter({ onComplete: () => setTimeout(loop, 1600) });
    loop();
  } else if (hw) { hw.innerHTML = `<span class="kx-static">${esc(glyph)}</span>`; }

  document.addEventListener('keydown', e => {
    if (document.getElementById('lb').classList.contains('on')) { return; }
    if (e.key === 'ArrowLeft') { location.href = `${KX}${prev}/`; }
    if (e.key === 'ArrowRight') { location.href = `${KX}${next}/`; }
  });
}

// ── lightbox: the image at full size + its attribution ──
function wireLightbox(images) {
  const lb = document.getElementById('lb');
  let at = 0;
  const show = i => {
    at = (i + images.length) % images.length;
    const im = images[at], src = safeUrl(im.source), note = plain(im.note);
    lb.querySelector('img').src = KX + im.file;
    lb.querySelector('.lb-cap').innerHTML = `<div class="lb-title">${esc(im.title)}
        <span class="lb-tier lb-${im.tier}">${im.tier}</span></div>
      <div>${esc(im.credit || 'unknown author')} · ${esc(im.license)}${src ? ` · <a href="${esc(src)}" target="_blank" rel="noopener">source ↗</a>` : ''}</div>
      ${note ? `<div class="lb-note">${esc(note.length > 280 ? note.slice(0, 280) + '…' : note)}</div>` : ''}`;
    lb.classList.add('on');
  };
  document.querySelectorAll('.kx-img').forEach(b => (b.onclick = () => show(+b.dataset.i)));
  lb.onclick = e => { if (!e.target.closest('a')) { lb.classList.remove('on'); } };
  document.addEventListener('keydown', e => {
    if (!lb.classList.contains('on')) { return; }
    if (e.key === 'Escape') { lb.classList.remove('on'); }
    if (e.key === 'ArrowRight') { show(at + 1); }
    if (e.key === 'ArrowLeft') { show(at - 1); }
  });
}

function containsOf(glyph) {
  return getJSON('/data/edges.json').then(ed => ed.edges
    .filter(e => e.kind === 'composes' && e.from === `g:${glyph}` && e.to.startsWith('g:'))
    .map(e => e.to.slice(2)))
    .catch(() => []);
}

const m = location.pathname.match(/\/(\d+)\/?$/);
loadAll().then(D => {
  if (!m) { renderIndex(D); return; }
  const n = +m[1], r = D.byNum[n], c = D.cards[n] || {};
  return containsOf((r && r.glyph) || c.glyph).then(cs => renderRadical(D, n, cs));
}).catch(err => {
  document.getElementById('kx').innerHTML = `<p class="kx-empty">Could not load: ${esc(err.message)}</p>`;
});
})();
