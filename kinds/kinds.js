// Kinds of one thing: /kinds/<slug>/ (r:box → cardboard box, crate, lunch box …), and
// /kinds/ listing every category. A category is a referent that others are `isa` kinds
// of (data/referents.json, docs/category-referents.md); data/build-pages.py writes
// /kinds/kinds.json and one shell per category, so no server rewrite is needed.
//
// Each kind is a picture with its word in the toggled language (中 / 日 / E), the same
// switch the radical pages use. In Chinese the kinds group by their last character (the
// head of the compound: 纸箱 and 饭盒 split into 箱 and 盒), since that split is the
// lesson; Japanese and English show one grid.

(() => {
const KD = '/kinds/';
const esc = s => String(s ?? '').replace(/[&<>"']/g,
  c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
// Image paths in kinds.json are relative to /kinds/ (the build's ../shared/referents/…).
const url = src => new URL(src, location.origin + KD).pathname;

const LANGS = { cn: { tag: '中' }, jp: { tag: '日' }, en: { tag: 'E' } };
const getLang = () => { try { const l = localStorage.getItem('kx:lang'); return l in LANGS ? l : 'cn'; } catch { return 'cn'; } };
const setLang = l => { try { localStorage.setItem('kx:lang', l); } catch { /* per-viewer only */ } };

// The head of a word: its last character (纸箱 → 箱).
const head = w => [...(w || '')].pop() || '';

// One kind's word, in one language: the word large, its reading under it. In Chinese
// the head character is marked, coloured by which group it heads.
function wordHtml(k, lang, heads) {
  const w = (k.word || {})[lang];
  if (!w) { return `<span class="kd-w kd-none">—</span>`; }
  const chars = [...w.text];
  const last = chars.length - 1;
  const text = lang === 'cn' && heads.has(chars[last])
    ? chars.slice(0, last).map(esc).join('') + `<b class="kd-head kd-h${[...heads].indexOf(chars[last])}">${esc(chars[last])}</b>`
    : esc(w.text);
  return `<span class="kd-w">${text}</span>${w.reading ? `<span class="kd-r">${esc(w.reading)}</span>` : ''}`;
}

function tile(k, lang, heads, order) {
  const im = (k.images || [])[0];
  const pic = im
    ? (order.push({ ...im, label: k.label }),
      `<button class="kx-img" data-k="${order.length - 1}" title="${esc(k.label)}"${im.bg ? ` style="background:${esc(im.bg)}"` : ''}>
        <img loading="lazy" src="${esc(url(im.src))}" alt="${esc(k.label)}"></button>`)
    : `<div class="kx-img kd-empty">${esc(k.label)}</div>`;
  const words = lang === 'en'
    ? `<span class="kd-en">${esc(k.label)}</span><span class="kd-both">${wordHtml(k, 'cn', heads)}</span><span class="kd-both">${wordHtml(k, 'jp', heads)}</span>`
    : wordHtml(k, lang, heads);
  return `<figure class="kx-cell kd-cell">${pic}<figcaption>${words}</figcaption></figure>`;
}

// Chinese: one section per head character shared by two or more kinds (箱, 盒), then the
// rest. Other languages: one grid, in file order.
function grid(cat, lang, order) {
  const count = {};
  cat.kinds.forEach(k => { const h = head(((k.word || {}).cn || {}).text); count[h] = (count[h] || 0) + 1; });
  const heads = new Set(Object.keys(count).filter(h => h && count[h] > 1));
  if (lang !== 'cn' || !heads.size) {
    return `<div class="kx-gal">${cat.kinds.map(k => tile(k, lang, heads, order)).join('')}</div>`;
  }
  const groups = [...heads].map(h => [h, cat.kinds.filter(k => head(((k.word || {}).cn || {}).text) === h)]);
  const rest = cat.kinds.filter(k => !heads.has(head(((k.word || {}).cn || {}).text)));
  if (rest.length) { groups.push(['', rest]); }
  return groups.map(([h, ks], i) => `<section class="kx-sense">
    ${h ? `<h2 class="kd-group-h"><span class="kd-head kd-h${i}">${esc(h)}</span></h2>` : ''}
    <div class="kx-gal">${ks.map(k => tile(k, lang, heads, order)).join('')}</div></section>`).join('');
}

function render(cats, slug) {
  const cat = cats[slug];
  let lang = getLang();
  const order = [];
  const toggle = Object.entries(LANGS).map(([k, L]) =>
    `<button class="kx-tog" data-lang="${k}" aria-pressed="${k === lang}">${L.tag}</button>`).join('');
  const back = cat.radical
    ? `<a href="/kangxi/${cat.radical.kx}/">← <span class="kd-rad">${esc(cat.radical.glyph)}</span> ${cat.radical.kx}</a>` : '<span></span>';
  const nav = `<nav class="kx-nav">${back}<a href="${KD}" class="kx-home">各种</a><span></span></nav>`;
  const lead = (cat.images || []).find(im => im.lead) || (cat.images || [])[0];

  const body = () => {
    order.length = 0;
    document.title = `${cat.title[lang]} · lang-pages`;
    const leadPic = lead
      ? (order.push({ ...lead, label: cat.label }),
        `<button class="kx-img kd-lead" data-k="0"${lead.bg ? ` style="background:${esc(lead.bg)}"` : ''} title="${esc(cat.label)}">
          <img src="${esc(url(lead.src))}" alt="${esc(cat.label)}"></button>`)
      : '';
    const note = cat.note && cat.note[lang] ? `<p class="kd-note">${esc(cat.note[lang])}</p>` : '';
    return `<section class="kx-hero kd-hero">${leadPic}
      <h1 class="kd-title">${esc(cat.title[lang])}</h1>
      <div class="kx-tools"><div class="kx-toggle" role="group" aria-label="language">${toggle}</div></div>
      ${note}</section>
      <div class="kx-senses">${grid(cat, lang, order)}</div>
      <p class="kx-more">${cat.radical ? `<a href="/kangxi/${cat.radical.kx}/">${esc(cat.radical.glyph)} → 康熙部首 ${cat.radical.kx}</a> · ` : ''}<a href="/credits/">图片来源 <span class="en">credits</span></a></p>`;
  };
  const root = document.getElementById('kx');
  const paint = () => {
    root.innerHTML = nav + body() + nav;
    root.querySelectorAll('.kx-tog').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.lang === lang)));
  };
  paint();
  root.onclick = e => {
    const t = e.target.closest('.kx-tog');
    if (t) { lang = t.dataset.lang; setLang(lang); paint(); return; }
    const b = e.target.closest('button.kx-img');
    if (b) { show(+b.dataset.k); }
  };

  // Lightbox: the picture at full size, its caption if it has one, and its credit.
  const lb = document.getElementById('lb');
  let at = 0;
  const show = k => {
    at = (k + order.length) % order.length;
    const im = order[at];
    lb.querySelector('img').src = url(im.src);
    const cap = (im.caption || {})[lang] || '';
    lb.querySelector('.lb-cap').innerHTML = (cap ? `<div class="lb-caption">${esc(cap)}</div>` : '')
      + `<div class="lb-credit">${esc(im.label)} · ${esc(im.credit || 'unknown author')}`
      + `${im.license ? ` · ${esc(im.license)}` : ''} · <a href="/credits/#${encodeURIComponent(im.src.split('/').pop())}">credits</a></div>`;
    lb.classList.add('on');
  };
  lb.onclick = e => { if (!e.target.closest('a')) { lb.classList.remove('on'); } };
  document.addEventListener('keydown', e => {
    if (!lb.classList.contains('on') || e.ctrlKey || e.metaKey || e.altKey) { return; }
    if (e.key === 'Escape') { lb.classList.remove('on'); }
    if (e.key === 'ArrowRight') { show(at + 1); }
    if (e.key === 'ArrowLeft') { show(at - 1); }
  });
}

// /kinds/: every category, each a tile with its lead picture and title.
function index(cats) {
  const lang = getLang();
  document.title = '各种 · lang-pages';
  const tiles = Object.entries(cats).map(([slug, c]) => {
    const im = (c.images || []).find(i => i.lead) || (c.images || [])[0] || (c.kinds[0] || {}).images?.[0];
    return `<figure class="kx-cell"><a class="kx-img" href="${KD}${encodeURIComponent(slug)}/"${im && im.bg ? ` style="background:${esc(im.bg)}"` : ''}>
      ${im ? `<img src="${esc(url(im.src))}" alt="${esc(c.label)}">` : ''}</a>
      <figcaption>${esc(c.title[lang])} · ${c.kinds.length}</figcaption></figure>`;
  }).join('');
  document.getElementById('kx').innerHTML = `<nav class="kx-nav"><a href="/kangxi/">部首</a><span class="kx-home">各种</span><span></span></nav>
    <section class="kx-hero"><h1 class="kd-title">各种 · いろいろ <span class="en">· kinds</span></h1></section>
    <div class="kx-senses"><div class="kx-gal">${tiles}</div></div>`;
}

const fail = msg => { document.getElementById('kx').innerHTML = `<p class="kx-empty">${esc(msg)} · <a href="${KD}">各种</a></p>`; };
const slug = decodeURIComponent(location.pathname.replace(/^\/kinds\/?/, '').replace(/\/$/, ''));
fetch(KD + 'kinds.json').then(r => { if (!r.ok) { throw new Error(`kinds.json: ${r.status}`); } return r.json(); })
  .then(cats => {
    if (!slug) { index(cats); return; }
    if (cats[slug]) { render(cats, slug); return; }
    fail(`No kinds page "${slug}"`);
  })
  .catch(err => fail(`Could not load: ${err.message}`));
})();
