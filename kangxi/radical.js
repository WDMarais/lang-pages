// One Kangxi radical, public: /kangxi/<n>/ (and /kangxi/<glyph>/, which redirects to
// its number). Every page is the same shell (data/build-pages.py writes them); this
// reads the radical from the URL and renders it from the public deck alone — the
// draft gallery stays behind the login. Same layout as the draft page
// (shared/radical-page.css): the glyph drawing itself, one language's sound (中 by
// default, 日 / E on the toggle), its example word, then the referent images — one
// section per sense, and none at all while a sense has no images yet.
//
// Data: /kangxi/kangxi.json, the 214-card deck (readings, audio keys, referents).

(() => {
const KX = '/kangxi/';
const esc = s => String(s ?? '').replace(/[&<>"']/g,
  c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
// The deck's image paths are relative to /kangxi/; these pages sit one level deeper.
const deckUrl = src => new URL(src, location.origin + KX).pathname;

// One language at a time; the choice is a per-viewer convenience shared with the
// draft page, so storage failing just means Chinese.
const LANGS = {
  cn: { tag: '中', key: 'cnAudioKey', ex: 'cnExAudioKey', bank: '/audio/cn/' },
  jp: { tag: '日', key: 'jpAudioKey', ex: 'jpExAudioKey', bank: '/audio/jp/' },
  en: { tag: 'E' },
};
const getLang = () => { try { const l = localStorage.getItem('kx:lang'); return l in LANGS ? l : 'cn'; } catch { return 'cn'; } };
const setLang = l => { try { localStorage.setItem('kx:lang', l); } catch { /* per-viewer only */ } };
const playBtn = src => `<button class="vplay kx-play" data-src="${esc(src)}" aria-label="play">▶</button>`;

function sound(c, lang) {
  if (lang === 'en') {
    return `<span class="kx-rr">${esc((c.cn && c.cn.gloss) || '—')}</span><span class="kx-num">Kangxi ${c.kx}</span>`;
  }
  const v = c[lang], L = LANGS[lang];
  const src = c[L.key] ? `${L.bank}${c[L.key]}.mp3` : '';
  if (!v || !(v.reading || src)) { return '<span class="kx-rr kx-none">—</span>'; }
  // The name only when it isn't the glyph itself (a radical form named by its parent).
  return `${v.name && v.name !== c.glyph ? `<span class="kx-rname">${esc(v.name)}</span>` : ''}
    ${v.reading ? `<span class="kx-rr">${esc(v.reading)}</span>` : ''}${src ? playBtn(src) : ''}`;
}

// Under the sound: the card's one-line note and its example word, in the toggled
// language (English shows the CN side's glosses).
function about(c, lang) {
  const L = LANGS[lang === 'en' ? 'cn' : lang], v = c[lang === 'en' ? 'cn' : lang] || {};
  const ex = v.appearsIn, src = c[L.ex] ? `${L.bank}${c[L.ex]}.mp3` : '';
  const exLine = ex ? `<div class="kx-ex"><span class="kx-exl">例</span><span class="kx-exc">${esc(ex.char)}</span>
    ${lang === 'en' ? `<span class="kx-exg">${esc(ex.gloss)}</span>` : `<span class="kx-exr">${esc(ex.reading)}</span>${src ? playBtn(src) : ''}`}</div>` : '';
  const extra = v.extra && lang !== 'en' ? `<p class="kx-extra">${esc(v.extra)}</p>` : '';
  return everyday(c, lang) + extra + exLine;
}

// How the radical lives in today's language (EVERYDAY_KIND in cards3.js): the kind,
// the modern form (简体 / 新字体) when it differs, the word people actually use, a ⚠
// when simplification merged it with another character. English shows both
// languages' kinds side by side, plus the radical's (English) note.
function everyday(c, lang) {
  const row = (l, ev) => {
    if (!ev || !EVERYDAY_KIND[ev.kind]) { return ''; }
    const k = EVERYDAY_KIND[ev.kind];
    const formTag = l === 'cn' ? '简体' : '新字体';
    return `<div class="kx-ev"><span class="rk-evk rk-evk-${ev.kind}" title="${esc(k.en)}">${lang === 'en' ? `${LANGS[l].tag} ${esc(k.en)}` : esc(k.zh)}</span>
      ${ev.form ? `<span class="kx-evf"><span class="kx-exl">${formTag}</span> ${esc(ev.form)}</span>` : ''}
      ${ev.merged ? '<span class="rk-evw" title="simplification merged this with another character">⚠</span>' : ''}
      ${ev.text && lang !== 'en' ? `<span class="kx-evt">${esc(ev.text)}</span>` : ''}</div>`;
  };
  const rows = lang === 'en' ? row('cn', c.cn && c.cn.everyday) + row('jp', c.jp && c.jp.everyday)
    : row(lang, c[lang] && c[lang].everyday);
  // The note is English, so only the English view shows it: 中 / 日 stay target-language.
  const note = c.kxNote && lang === 'en' ? `<p class="kx-extra">${esc(c.kxNote)}</p>` : '';
  return rows + note;
}

// A section's badge: its role (KX_ROLE in cards3.js: original / shape / now) in the
// toggled language, else its number.
const roleBadge = (r, i, lang) => (KX_ROLE[r.role] || {})[lang] || String(i + 1);

// An image's caption in the toggled language (data/clips.py CAPTIONS, or a photo's
// sentence from data/sentences.json); '' when it has none.
const capText = (im, lang) => (im.caption || {})[lang] || '';

// The caption as linked tokens, when its sentence is segmented (im.seg[lang]): a
// token that names a word or glyph links to its /glyph/ dossier, and each character
// that contains this page's radical (im.hit, from the build) is marked. A token the
// graph lacks yet (`miss`) is no link: its characters that have a card (t.cards) link
// to that card, the rest are dashed. All of it only shows while the highlight toggle
// is on (.kx-hl): off, it reads as a plain sentence.
function capHtml(im, lang) {
  const toks = (im.seg || {})[lang];
  if (!toks) { return esc(capText(im, lang)); }
  const hit = new Set(im.hit || []);
  const chars = t => [...t].map(ch => hit.has(ch) ? `<mark class="kx-hit">${esc(ch)}</mark>` : esc(ch)).join('');
  const link = (id, inner) => `<a class="kx-w" href="/glyph/#${encodeURIComponent(id)}" tabindex="-1">${inner}</a>`;
  const missing = t => [...t.t].map((ch, i) => (t.cards || [])[i]
    ? link(t.cards[i], chars(ch))
    : `<span class="kx-miss">${chars(ch)}</span>`).join('');
  return toks.map(t => !t.id ? chars(t.t) : t.miss ? missing(t) : link(t.id, chars(t.t))).join('');
}
const HL = { cn: '标注', jp: '注目', en: 'highlight' };
const getHl = () => { try { return localStorage.getItem('kx:hl') === '1'; } catch { return false; } };
const setHl = on => { try { localStorage.setItem('kx:hl', on ? '1' : '0'); } catch { /* per-viewer only */ } };
const hasSeg = c => (c.referents || []).some(r => (r.images || []).some(im => im.seg));

// One section per sense that has images; badged and labelled only when there are
// several, so a single-sense radical is just its pictures. Fills `order` for the lightbox.
// Images within a sense come in a fresh order each load (cards3 shuffled: no fixed
// position to memorise), except that a photo with a sentence leads: it carries the
// sense's example sentence. A clip flagged lead (data/clips.py LEADS) leads instead, and
// the photos all shuffle. The senses themselves keep their authored order.
function senses(c, order, lang) {
  const live = (c.referents || []).filter(r => (r.images || []).length);
  const many = live.length > 1;
  return live.map((r, i) => {
    const isLead = r.images.some(im => im.lead) ? (im => im.lead) : (im => im.seg);
    const lead = r.images.filter(isLead), rest = r.images.filter(im => !isLead(im));
    const cells = [...lead, ...shuffled(rest)].map(im => {
      order.push({ ...im, label: r.label });
      // A solid (data/clips.py SOLIDS) shows its flat clip badged "3D" until clicked.
      const solid = im.solid ? ` data-solid="${esc(im.solid)}"` : '';
      // A clip's slot takes the clip's own tile colour, so a square clip in the 4:3
      // slot has no white bars beside it.
      const bg = im.bg ? ` style="background:${esc(im.bg)}"` : '';
      return `<figure class="kx-cell${isLead(im) ? ' kx-lead' : ''}"><button class="kx-img" data-k="${order.length - 1}"${solid}${bg} title="${esc(r.label)}">
        <img loading="lazy" src="${esc(deckUrl(im.src))}" alt="${esc(r.label)}">${
        im.solid ? '<span class="kx-3d">3D</span>' : ''}</button>${
        im.caption ? `<figcaption data-k="${order.length - 1}">${capHtml(im, lang)}</figcaption>` : ''}</figure>`;
    }).join('');
    const head = many ? `<h2 class="kx-sense-h"><span class="kx-sense-n" data-i="${i}">${esc(roleBadge(r, i, lang))}</span>${esc(r.label)}</h2>` : '';
    return `<section class="kx-sense">${head}<div class="kx-gal">${cells}</div></section>`;
  }).join('');
}

// When the original sense is a category (data/referents.json `isa`: 匚's box has
// cardboard boxes, crates, lunch boxes …), a link to its /kinds/ page.
const kindsLink = (c, lang) => c.kinds
  ? `<p class="kx-kinds"><a href="/kinds/${encodeURIComponent(c.kinds.slug)}/">${esc(c.kinds.title[lang])} →</a></p>` : '';

function render(cards, n) {
  const c = cards[n];
  document.title = `${c.glyph} · ${n} · 康熙部首`;
  window.LP_CRUMB = `${n} ${c.glyph}`;
  document.dispatchEvent(new CustomEvent('lp-crumb', { detail: `${n} ${c.glyph}` }));
  const prev = n > 1 ? n - 1 : 214, next = n < 214 ? n + 1 : 1;
  const nav = `<nav class="kx-nav"><a href="${KX}${prev}/" rel="prev">← ${prev}</a>
    <a href="${KX}" class="kx-home">部首</a><a href="${KX}${next}/" rel="next">${next} →</a></nav>`;
  let lang = getLang();
  const toggle = Object.entries(LANGS).map(([k, L]) =>
    `<button class="kx-tog" data-lang="${k}" aria-pressed="${k === lang}">${L.tag}</button>`).join('');
  const order = [];
  let hl = getHl();
  const hlBtn = hasSeg(c) ? `<button class="kx-hl-tog" aria-pressed="${hl}" title="mark the words in the sentences, and the characters that contain ${esc(c.glyph)}">${HL[lang]}</button>` : '';
  document.getElementById('kx').innerHTML = nav + `<section class="kx-hero">
    <div class="kx-hw" data-char="${esc(c.glyph)}"></div>
    <div class="kx-sound">${sound(c, lang)}</div>
    <div class="kx-tools"><div class="kx-toggle" role="group" aria-label="language">${toggle}</div>${hlBtn}</div>
    <div class="kx-about">${about(c, lang)}</div></section>
    <div class="kx-senses${hl ? ' kx-hl' : ''}">${senses(c, order, lang)}</div>
    ${kindsLink(c, lang)}
    <p class="kx-more"><a href="/graph/#${encodeURIComponent(c.glyph)}">${esc(c.glyph)} → 字图 <span class="en">graph</span></a>
      · <a href="/credits/">图片来源 <span class="en">credits</span></a></p>` + nav;

  document.querySelector('.kx-toggle').onclick = e => {
    const b = e.target.closest('.kx-tog');
    if (!b) { return; }
    lang = b.dataset.lang;
    setLang(lang);
    document.querySelector('.kx-sound').innerHTML = sound(c, lang);
    document.querySelector('.kx-about').innerHTML = about(c, lang);
    const kl = document.querySelector('.kx-kinds');
    if (kl) { kl.outerHTML = kindsLink(c, lang); }
    const live = (c.referents || []).filter(r => (r.images || []).length);
    document.querySelectorAll('.kx-sense-n').forEach(n => { n.textContent = roleBadge(live[+n.dataset.i], +n.dataset.i, lang); });
    document.querySelectorAll('.kx-cell figcaption').forEach(f => { f.innerHTML = capHtml(order[+f.dataset.k], lang); });
    document.querySelectorAll('.kx-tog').forEach(x => x.setAttribute('aria-pressed', String(x === b)));
    const hb = document.querySelector('.kx-hl-tog');
    if (hb) { hb.textContent = HL[lang]; }
  };
  const hb = document.querySelector('.kx-hl-tog');
  if (hb) {
    hb.onclick = () => {
      hl = !hl;
      setHl(hl);
      hb.setAttribute('aria-pressed', String(hl));
      document.querySelector('.kx-senses').classList.toggle('kx-hl', hl);
      document.querySelectorAll('.kx-w').forEach(a => { a.tabIndex = hl ? 0 : -1; });
    };
    if (hl) { document.querySelectorAll('.kx-w').forEach(a => { a.tabIndex = 0; }); }
  }

  // Lightbox: the image at full size + its attribution (CC BY needs it).
  const lb = document.getElementById('lb');
  let at = 0;
  const show = k => {
    at = (k + order.length) % order.length;
    const im = order[at];
    lb.querySelector('img').src = deckUrl(im.src);
    const cap = capText(im, lang);
    lb.querySelector('.lb-cap').innerHTML = (cap ? `<div class="lb-caption${hl ? ' kx-hl' : ''}">${capHtml(im, lang)}</div>` : '')
      + `<div class="lb-credit">${esc(im.label)} · ${esc(im.credit || 'unknown author')}`
      + `${im.license ? ` · ${esc(im.license)}` : ''} · <a href="/credits/#${encodeURIComponent(im.src.split('/').pop())}">credits</a></div>`;
    lb.classList.add('on');
  };
  document.querySelector('.kx-senses').onclick = e => {
    const b = e.target.closest('button.kx-img');
    if (!b) { return; }
    if (b.dataset.solid) { liven(b); } else { show(+b.dataset.k); }
  };
  lb.onclick = e => { if (!e.target.closest('a')) { lb.classList.remove('on'); } };
  document.addEventListener('keydown', e => {
    if (e.ctrlKey || e.metaKey || e.altKey) { return; }
    if (lb.classList.contains('on')) {
      if (e.key === 'Escape') { lb.classList.remove('on'); }
      if (e.key === 'ArrowRight') { show(at + 1); }
      if (e.key === 'ArrowLeft') { show(at - 1); }
      return;
    }
    if (e.key === 'ArrowLeft') { location.href = `${KX}${prev}/`; }
    if (e.key === 'ArrowRight') { location.href = `${KX}${next}/`; }
  });

  const hw = document.querySelector('.kx-hw');
  if (typeof hzCreate === 'function' && c.animated) {
    const w = hzCreate(hw, c.glyph, 200);
    if (!window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      const loop = () => w.animateCharacter({ onComplete: () => setTimeout(loop, 1600) });
      loop();
    }
  } else { hw.innerHTML = `<span class="kx-static">${esc(c.glyph)}</span>`; }
}

// A solid's clip → the solid itself, turned by dragging (shared/solid.js, fetched on the
// first click only, so pages without one never load it). If it can't load, the
// clip opens in the lightbox like any other image.
let solidJs;
function liven(b) {
  solidJs = solidJs || new Promise((ok, no) => {
    const s = Object.assign(document.createElement('script'), { src: '/shared/solid.js', onload: ok, onerror: no });
    document.head.append(s);
  });
  solidJs.then(() => {
    const live = Object.assign(document.createElement('div'), { className: 'kx-img kx-live' });
    live.innerHTML = '<span class="kx-3d">3D</span>';
    b.replaceWith(live);
    window.kxSolid(live, b.dataset.solid);
    live.querySelector('svg').focus({ preventScroll: true });
  }, () => { delete b.dataset.solid; b.click(); });
}

const fail = msg => { document.getElementById('kx').innerHTML = `<p class="kx-empty">${esc(msg)} · <a href="${KX}">部首</a></p>`; };
const seg = decodeURIComponent(location.pathname.replace(/\/$/, '').split('/').pop());
fetch(KX + 'kangxi.json').then(r => { if (!r.ok) { throw new Error(`kangxi.json: ${r.status}`); } return r.json(); })
  .then(deck => {
    const cards = {}, byGlyph = {};
    deck.groups.forEach(g => g.cards.forEach(c => { if (c.kx) { cards[c.kx] = c; byGlyph[c.glyph] = c.kx; } }));
    if (/^\d+$/.test(seg) && cards[+seg]) { render(cards, +seg); return; }
    if (byGlyph[seg]) { location.replace(`${KX}${byGlyph[seg]}/`); return; }
    fail(`没有这个部首：“${seg}”`);
  })
  .catch(err => fail(`Could not load: ${err.message}`));
})();
