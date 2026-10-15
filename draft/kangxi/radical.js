// Draft Kangxi pages (/draft/kangxi/ and /draft/kangxi/<n>/), behind the owner login.
// One script for both: the index renders the 214-tile grid, a numbered page renders
// that radical, deliberately sparse — stroke animation, one language's sound (中 by
// default, 日 on the toggle), and the imported gallery by tier (keep / sentence /
// pool). English only on asking: the E toggle. Read-only for now; the annotation mode layers on top.
//
// Data (root-absolute, so any page depth works):
//   /draft/kangxi/gallery.json   data/kangxi-import.py output (gated)
//   /kangxi/kangxi.json          the public 214-card deck: readings, audio keys

(() => {
const KX = '/draft/kangxi/';
const esc = s => String(s ?? '').replace(/[&<>"']/g,
  c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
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
    tiles.push(`<a class="kx-tile" href="${KX}${n}/">
      <div class="kx-thumb">${im ? `<img loading="lazy" src="${KX}${esc(im.file)}" alt="">` : `<span class="kx-thumb-g">${esc(glyph)}</span>`}</div>
      <div class="kx-cap"><span class="kx-g">${esc(glyph)}</span>
        <span class="kx-cnt" title="touchstones · sentence · pool">${r ? `${k}·${s}·${p}` : '—'}</span><span class="kx-num">${n}</span></div></a>`);
  }
  host.innerHTML = `<div class="kx-grid">${tiles.join('')}</div>`;
}

// ── one radical ──
// One language at a time: Chinese by default; Japanese, or English on asking, via the
// toggle. The choice is a per-viewer convenience, so storage failing just means Chinese.
const LANGS = {
  cn: { tag: '中', key: 'cnAudioKey', bank: '/audio/cn/' },
  jp: { tag: '日', key: 'jpAudioKey', bank: '/audio/jp/' },
  en: { tag: 'E' },
};
const getLang = () => { try { const l = localStorage.getItem('kx:lang'); return l in LANGS ? l : 'cn'; } catch { return 'cn'; } };
const setLang = l => { try { localStorage.setItem('kx:lang', l); } catch { /* per-viewer only */ } };

function sound(c, glyph, lang, meaning, n) {
  if (lang === 'en') {
    return `<span class="kx-rr">${esc(meaning || '—')}</span><span class="kx-num">Kangxi ${n}</span>`;
  }
  const v = c[lang], L = LANGS[lang];
  const src = c[L.key] ? `${L.bank}${c[L.key]}.mp3` : '';
  if (!v || !(v.reading || src)) { return '<span class="kx-rr kx-none">—</span>'; }
  // The name only when it isn't the glyph itself (a radical form named by its parent).
  return `${v.name && v.name !== glyph ? `<span class="kx-rname">${esc(v.name)}</span>` : ''}
    ${v.reading ? `<span class="kx-rr">${esc(v.reading)}</span>` : ''}
    ${src ? `<button class="vplay kx-play" data-src="${esc(src)}" aria-label="play">▶</button>` : ''}`;
}

// Each tier's name and what it promises, said once above it, in the toggled language.
const TIER_TEXT = {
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
};

function tile(im, i) {
  return `<button class="kx-img" data-i="${i}" title="${esc(im.title)}">
    <img loading="lazy" src="${KX}${esc(im.file)}" alt="${esc(im.title)}"></button>`;
}

function renderRadical(D, n) {
  const r = D.byNum[n], c = D.cards[n] || {};
  const glyph = (r && r.glyph) || c.glyph || '?';
  const meaning = (r && r.meaning) || (c.cn && c.cn.gloss) || '';
  const images = r ? r.images : [];
  document.title = `${glyph} · ${n} · Kangxi draft`;

  const prev = n > 1 ? n - 1 : 214, next = n < 214 ? n + 1 : 1;
  const nav = `<nav class="kx-nav">
    <a href="${KX}${prev}/" rel="prev">← ${prev}</a>
    <a href="${KX}" class="kx-home">部首</a>
    <a href="${KX}${next}/" rel="next">${next} →</a></nav>`;

  let lang = getLang();
  const toggle = Object.entries(LANGS).map(([k, L]) =>
    `<button class="kx-tog" data-lang="${k}" aria-pressed="${k === lang}">${L.tag}</button>`).join('');
  const hero = `<section class="kx-hero">
    <div class="kx-hw" data-char="${esc(glyph)}"></div>
    <div class="kx-sound">${sound(c, glyph, lang, meaning, n)}</div>
    <div class="kx-toggle" role="group" aria-label="language">${toggle}</div></section>`;

  const sections = ['keep', 'sentence', 'pool'].map(t => {
    const list = images.map((x, i) => [x, i]).filter(([x]) => x.tier === t);
    if (!list.length) { return ''; }
    const [name, note] = TIER_TEXT[t][lang];
    const body = `<p class="kx-tnote" data-tier="${t}">${note}</p><div class="kx-gal">${list.map(([x, i]) => tile(x, i)).join('')}</div>`;
    const head = `<span class="kx-tname" data-tier="${t}">${name}</span> <span class="kx-n">${list.length}</span>`;
    // The pool is the least curated tier: folded by default so the page stays at-a-glance.
    return t === 'pool'
      ? `<details class="kx-tier"><summary><h2>${head}</h2></summary>${body}</details>`
      : `<section class="kx-tier"><h2>${head}</h2>${body}</section>`;
  }).join('');

  document.getElementById('kx').innerHTML = nav + hero
    + (images.length ? sections : `<p class="kx-empty">No images yet.</p>`) + nav;

  document.querySelectorAll('.kx-tog').forEach(b => (b.onclick = () => {
    lang = b.dataset.lang;
    setLang(lang);
    document.querySelector('.kx-sound').innerHTML = sound(c, glyph, lang, meaning, n);
    document.querySelectorAll('.kx-tname').forEach(e => (e.textContent = TIER_TEXT[e.dataset.tier][lang][0]));
    document.querySelectorAll('.kx-tnote').forEach(e => (e.textContent = TIER_TEXT[e.dataset.tier][lang][1]));
    document.querySelectorAll('.kx-tog').forEach(x => x.setAttribute('aria-pressed', String(x === b)));
  }));
  wireLightbox(images);
  const hw = document.querySelector('.kx-hw');
  if (hw && typeof hzCreate === 'function' && c.animated) {
    const w = hzCreate(hw, glyph, 200);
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
    // Attribution only (CC BY needs it); the source's own descriptions stay off the page.
    const im = images[at], src = safeUrl(im.source);
    lb.querySelector('img').src = KX + im.file;
    lb.querySelector('.lb-cap').innerHTML = `<div class="lb-credit">${esc(im.credit || 'unknown author')}
      · ${esc(im.license)}${src ? ` · <a href="${esc(src)}" target="_blank" rel="noopener">source ↗</a>` : ''}</div>`;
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

const m = location.pathname.match(/\/(\d+)\/?$/);
loadAll().then(D => {
  if (m) { renderRadical(D, +m[1]); } else { renderIndex(D); }
}).catch(err => {
  document.getElementById('kx').innerHTML = `<p class="kx-empty">Could not load: ${esc(err.message)}</p>`;
});
})();
