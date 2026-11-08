// Shared comparison-card renderer: 中文 · 日本語 side by side (a course add-on's
// private page may add its own column either side — registerColumn below).
// A page supplies its data file via <div id="cards" data-src="...json">.
// JSON shape: { groups: [ { title?, sub?, cards: [...] } ] }
// A card animates its stroke order via HanziWriter when it sets `animated: true`;
// otherwise the diagram is just the crisp Kai glyph — for deferred / un-tuned cards.

// Page-level layout mode, set from <div id="cards" data-layout="…">. Default ''
// = the comparison card; 'radical' = the lighter /kangxi/ card.
let LAYOUT = '';

// Audio resolves to the shared, content-keyed banks that build-pages stamped onto
// the card: /audio/cn/<key>.mp3 (千→qian1, stroke names→hengzhegou) and
// /audio/jp/<key>.mp3 (セン→sen). Keyed by SOUND, not the glyph — so every reading
// qiān shares one clip and no per-card slug is needed. A readingless view carries no
// key; its play button isn't rendered (langView gates on the reading).
const CN_BANK = '/audio/cn/';
const JP_BANK = '/audio/jp/';
function cnSrc(c, ex) {
  const key = ex ? c.cnExAudioKey : c.cnAudioKey;
  return key ? `${CN_BANK}${key}.mp3` : '';
}
function jpSrc(c, ex) {
  const key = ex ? c.jpExAudioKey : c.jpAudioKey;
  return key ? `${JP_BANK}${key}.mp3` : '';
}

function diagram(c) {
  // Character cards opt into data-driven stroke-order animation (HanziWriter);
  // init happens after innerHTML in initHanzi(). Un-tuned cards degrade to the glyph.
  if (c.animated) { return html`<div class="sc-hw" data-char="${c.glyph}"></div>`; }
  return html`
        <svg class="sc-hero" viewBox="0 0 100 100" aria-hidden="true">
          <text class="sc-gtext" x="50" y="50">${c.glyph}</text>
        </svg>`;
}

function play(src) {
  return html`<button class="vplay sc-play" data-src="${src}" aria-label="play">▶</button>`;
}

function langView(cls, label, v, audioName, audioEx) {
  const name = html`<span class="sc-name">${v.name}</span>${
    v.reading ? html` <span class="sc-reading">${v.reading}</span>` : ''}`;
  const extra = v.extra ? html`<div class="sc-extra">${v.extra}</div>` : '';
  const ex = v.appearsIn ? html`
        <div class="sc-ex">
          <span class="sc-exlabel">例</span>
          <span class="sc-exchar">${v.appearsIn.char}</span>
          <span class="sc-reading">${v.appearsIn.reading}</span>
          <span class="en">— ${v.appearsIn.gloss}</span>
          ${play(audioEx)}
        </div>` : '';
  return html`
      <div class="sc-view ${cls}">
        <div class="sc-vlabel">${label}</div>
        <div class="sc-nameline">${name}${v.reading ? play(audioName) : ''}</div>
        <div class="sc-gloss en">${v.gloss || ''}</div>
        ${extra}${ex}
      </div>`;
}

// ── Extra columns: the hook a course add-on's private page renders through ──
// The comparison card is 中文 · 日本語; a page's own script may add a column on
// either side (CN-side left, JP-side right) with registerColumn(name, side, render)
// — after this file loads, before the deck fetch resolves. Public pages add none.
const COLUMNS = [];
function registerColumn(name, side, render) {
  COLUMNS.push({ name, side, render });
}
function cardColumns(side) {
  return COLUMNS.filter(col => col.side === side);
}

const TAG_LABEL = { stroke: '笔画', comp: '部件', char: '字' };

// Kangxi-spine stub: a radical we haven't built a full card for yet. Compact,
// greyed tile carrying only the canonical glyph + Kangxi number + meaning, so the
// /kangxi/ page is a complete, honest 214-deck with the gaps visible.
function renderStub(c) {
  return html`
    <div class="scard scard-stub" data-kx="${c.kx}" title="Kangxi ${c.kx} · ${c.meaning}">
      <span class="sc-kx">${c.kx}</span>
      <svg class="sc-hero sc-stub-glyph" viewBox="0 0 100 100" aria-hidden="true">
        <text class="sc-gtext" x="50" y="50">${c.glyph}</text>
      </svg>
      <div class="sc-stub-meaning en">${c.meaning}</div>
      <div class="sc-stub-py">${c.pinyin || ''}</div>
    </div>`;
}

// script chip: names the Han form(s) the card glyph is NOT (docs/traditional-
// script.md). `keyed` says which axis the glyph sits on; we surface the other
// side(s), each labelled 简 or 繁 with its sense (个→個/箇, 后→後/后) on hover.
// same → a faint 繁=简 affirming verified no-divergence (distinct from an
// unclassified glyph, which shows nothing). shinjitai-keyed (円) names both.
const SCRIPT_SLOTS = [['simplified', '简'], ['traditional', '繁']];
function scriptChip(s) {
  if (!s) { return ''; }
  if (s.same) {
    return html`<span class="sc-trad sc-trad-same" title="繁简同形 · simplified = traditional">繁=简</span>`;
  }
  const segs = [];
  for (const [key, lbl] of SCRIPT_SLOTS) {
    const form = s[key];
    if (!Array.isArray(form) || !form.length) { continue; }
    const forms = form.map(e => e.when
      ? html`<span class="sc-trad-g" title="${e.when}">${e.glyph}</span>`
      : html`<span class="sc-trad-g">${e.glyph}</span>`);
    segs.push(html`<span class="sc-trad-seg"><span class="sc-trad-lbl">${lbl}</span>${forms}</span>`);
  }
  if (!segs.length) { return ''; }
  return html`<span class="sc-trad">${segs}</span>`;
}

// ── 义 bay: the concrete-referent anchor, shared by /graph/ and /glyph/ ──────────
// One block per SENSE — the referent the glyph POINTS AT (image + label), plus the
// sound(s) that sense takes per language. This is the "a picture-and-sound of an
// elephant IS the referent" panel, deliberately NOT a gloss restatement, and it is
// the single home for the whole sense model: polysemy reads as ① life ② raw down
// the blocks, polyphony as せい vs なま across a block's readings. Lives here (both
// pages load cards3.js) so the graph #referent bay and the glyph dossier can't drift.
// Image is the referent's OWN picture when one is curated (data/referents.json →
// G.refImg, keyed by r:<slug>), falling back to the glyph's art otherwise — so each
// sense can show its own referent (① life ② raw) rather than all sharing the glyph.
function refReadingChips(rows) {
  const live = rows.filter(r => r.reading);
  if (!live.length) { return ''; }
  return html`<div class="ref-rds">${live.map(r => html`
        <span class="ref-lang ${r.cls}"><span class="ref-tag">${r.tag}</span><span class="ref-rd">${r.reading}</span>${r.src ? play(r.src) : ''}</span>`)}</div>`;
}
// resolve every sense of a node into {label, readings[], img} anchor blocks.
function refSenses(G, node) {
  const glyphImg = (node.media && node.media.image) || '';
  const refImg = G.refImg || {};
  // a sense's anchor image: its referent's own picture, else the glyph's art.
  const senseImg = rid => (rid && refImg[rid]) || glyphImg;
  if (node.kind === 'word') {
    const src = node.jpAudioKey ? `${JP_BANK}${node.jpAudioKey}.mp3`
      : node.cnAudioKey ? `${CN_BANK}${node.cnAudioKey}.mp3` : '';
    const tag = node.audience === 'cn' ? '中' : '日';
    const cls = node.audience === 'cn' ? 'ref-cn' : 'ref-jp';
    const rid = G.denotesOf[node.id];
    const label = (rid && G.refLabel[rid]) || node.gloss || '';
    return label ? [{ label, img: senseImg(rid), readings: [{ cls, tag, reading: node.reading || '', src }] }] : [];
  }
  // A glyph with more than one referent carries them all as `senses` — sense 0 first,
  // CN and JP readings grouped under whichever referent each language's sense points
  // at (build-graph; docs/sense-model.md), so 这 shows 中 zhè under "this" and 日 はう
  // under "to crawl" rather than はう under "this".
  if (node.senses) {
    const chip = (s, lang, cls, tag, bank) => {
      const v = s[lang] || {};
      const key = (v.audioKeys || [])[0];
      return { cls, tag, reading: (v.readings || [])[0] || '', src: key ? `${bank}${key}.mp3` : '' };
    };
    return node.senses.map(s => ({
      label: (s.denotes && G.refLabel[`r:${s.denotes}`]) || s.gloss || '',
      img: senseImg(s.denotes ? `r:${s.denotes}` : ''),
      readings: [chip(s, 'cn', 'ref-cn', '中', CN_BANK), chip(s, 'jp', 'ref-jp', '日', JP_BANK)],
    }));
  }
  const cn = G.bindById[`b:${node.glyph}@cn`], jp = G.bindById[`b:${node.glyph}@jp`];
  // sense 0 — the readings block; label handle is the referent, falling back to gloss.
  const prid = G.denotesOf[node.glyph];
  const primary = {
    label: (prid && G.refLabel[prid]) || (cn && cn.gloss) || (jp && jp.gloss) || '',
    img: senseImg(prid),
    readings: [
      { cls: 'ref-cn', tag: '中', reading: (cn && cn.readings[0]) || '', src: node.cnAudioKey ? `${CN_BANK}${node.cnAudioKey}.mp3` : '' },
      { cls: 'ref-jp', tag: '日', reading: (jp && jp.readings[0]) || '', src: node.jpAudioKey ? `${JP_BANK}${node.jpAudioKey}.mp3` : '' },
    ],
  };
  return [primary];
}
// opts.heroReadings: the caller already shows the readings + ▶ (/glyph/'s hero), so a
// single-sense bay drops its chips; several senses keep them (which reading goes with
// which referent is the point there).
function renderRefBay(G, node, opts = {}) {
  const senses = refSenses(G, node).filter(s => s.label);
  if (!senses.length) { return ''; }
  const many = senses.length > 1;
  const chips = many || !opts.heroReadings;
  // The referent leads each block — its label now, its image when one lands — so the
  // eye catches the MEANING (life vs raw), not the glyph (already huge in the card).
  // The label is NOT `.en`: hide-English must not strip it, or the blocks collapse
  // to bare readings with nothing saying which referent each one is.
  const blocks = senses.map((s, i) => html`
        <div class="ref-sense">
          ${many ? html`<span class="ref-num">${i + 1}</span>` : ''}
          ${s.img ? html`<img class="ref-img" src="${s.img}" alt="">` : ''}
          <div class="ref-info">
            <div class="ref-label">${s.label}</div>
            ${chips ? refReadingChips(s.readings) : ''}
          </div>
        </div>`);
  return html`
      <div class="ref-bay${many ? ' ref-poly' : ''}">
        <div class="ref-head"><span class="ref-mark">义</span><span class="ref-cap en">${many ? `referent · ${senses.length} senses` : 'referent'}</span></div>
        ${blocks}
      </div>`;
}

function renderCard(c) {
  if (c.stub) { return renderStub(c); }
  const img = c.image ? html`<img class="sc-img" src="${c.image}" alt="">` : '';
  const tagCls = c.tag === 'char' ? 'tag-char' : (c.tag === 'comp' ? 'tag-comp' : '');
  const tag = html`<span class="sc-tag ${tagCls}">${TAG_LABEL[c.tag] || '笔画'}</span>`;
  const kx = c.kx ? html`<span class="sc-kx">${c.kx}</span>` : '';
  const left = cardColumns('left'), right = cardColumns('right');
  return html`
    <div class="scard">
      <div class="sc-glyph">
        ${kx}
        ${diagram(c)}
        ${tag}
        ${scriptChip(c.script)}
        ${img}
      </div>
      <div class="sc-views sc-n${left.length + right.length + 2}">
        ${left.map(col => col.render(c))}
        ${langView('v-cn', '中文', c.cn, cnSrc(c, false), cnSrc(c, true))}
        ${langView('v-jp', '日本語', c.jp, jpSrc(c, false), jpSrc(c, true))}
        ${right.map(col => col.render(c))}
      </div>
    </div>`;
}

// ── Radical card (/kangxi/) — light on text, referent-image-forward ──
// Left: animated glyph (+ Kangxi №) over a readings block that toggles CN⇄JP
// (page-level, via toggleLang). Right: a scrollable referent-image gallery — the
// anchor that also absorbs cross-program label divergence (person/man). Images
// are a later content pass; until then the gallery shows a labelled empty state.
function readingLine(langCls, v, audioName) {
  return html`
      <div class="rk-lang ${langCls}">
        <div class="rk-nameline"><span class="sc-name">${v.name}</span>${
          v.reading ? html` <span class="sc-reading">${v.reading}</span>` : ''}${v.reading ? play(audioName) : ''}</div>
        <div class="rk-gloss en">${v.gloss || ''}</div>
        ${everydayLine(v.everyday)}
      </div>`;
}

// How a Kangxi radical lives in today's language, per language (symbol field
// readings.{cn,jp}.everyday). Kangxi is a 1716 dictionary index, so many radicals
// aren't the word people actually use: 口 is 嘴 in speech, 黽 is 青蛙.
const EVERYDAY_KIND = {
  W: { zh: '常用', en: 'everyday word' },
  C: { zh: '组词', en: 'lives on in words; everyday word differs' },
  H: { zh: '古', en: 'historical, not in everyday use' },
  M: { zh: '部件', en: 'a part or stroke, not a word' },
};

// Tile line: kind chip + the everyday word(s), one line, full text on hover.
function everydayLine(ev) {
  if (!ev || !EVERYDAY_KIND[ev.kind]) { return ''; }
  const k = EVERYDAY_KIND[ev.kind];
  const text = [ev.form, ev.text].filter(Boolean).join(' · ');
  return html`<div class="rk-ev" title="${k.en}${text ? ` — ${text}` : ''}"><span class="rk-evk rk-evk-${ev.kind}">${k.zh}</span>${
    ev.merged ? html`<span class="rk-evw">⚠</span>` : ''}${text}</div>`;
}

// Flatten a card's referents to a single image list (each tagged with its label).
function refImages(referents) {
  return (referents || []).flatMap(r =>
    (r.images || []).map(im => ({ ...im, label: r.label })));
}

// A fresh random order on every page load (Fisher–Yates, copy). Image order is
// rotated on purpose: a fixed layout lets "the top-left picture" stand in for the
// meaning, a cheap proxy the learner would memorise instead of the referent.
function shuffled(xs) {
  const a = [...xs];
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}

const refTitle = im => `${im.label} · ${im.credit || 'unknown author'}${im.license ? ' (' + im.license + ')' : ''}`;

// Hero collage: show up to 4 available referents at once — the CC0 schematic (the
// controlled anchor) alongside real photos. Layout is count-aware (1 fills, 2
// split, 3 banner+pair, 4 quad); SVGs `contain` so the diagram never crops,
// photos `cover`. Fewer referents → fewer cells, no gaps. Which 4, and where each
// sits, rotates per load (see shuffled): deal round-robin across the senses, each
// sense shuffled, so a multi-sense radical still shows every sense it can. A clean
// diagram (SVG), when the radical has one, is always among the 4 — its slot rotates.
const isSvg = im => /\.svg(\?|$)/.test(im.src);
const refCell = im => html`<img class="rk-cell ${isSvg(im) ? 'rk-cell-svg' : 'rk-cell-photo'}" src="${im.src}" alt="${im.label}" title="${refTitle(im)}">`;

function refCollage(referents) {
  const piles = (referents || []).map(r =>
    shuffled((r.images || []).map(im => ({ ...im, label: r.label, role: r.role })))).filter(p => p.length);
  if (piles.length > 1) { return senseCollage(piles); }
  const diagram = shuffled(piles.flat().filter(isSvg))[0];
  const dealt = diagram ? [diagram] : [];
  if (diagram) { piles.forEach((p, i) => { piles[i] = p.filter(im => im !== diagram); }); }
  for (let k = 0; dealt.length < 4 && piles.some(p => k < p.length); k++) {
    piles.forEach(p => { if (k < p.length && dealt.length < 4) { dealt.push(p[k]); } });
  }
  const imgs = shuffled(dealt);
  if (!imgs.length) { return null; }
  return html`<div class="rk-hero rk-hero-n${imgs.length}">${imgs.map(refCell)}</div>`;
}

// What a Kangxi image block shows, named in the page's language (build-pages'
// attach_kangxi_senses sets `role`): the radical's original sense, or its shape as a
// component (儿: the legs 人 takes at the bottom). Shared with /kangxi/<n>/.
const KX_ROLE = {
  original: { cn: '本义', jp: '原義', en: 'original' },
  shape: { cn: '字形', jp: '字形', en: 'shape' },
  now: { cn: '今义', jp: '今義', en: 'now' },
};

// A multi-sense radical (儿 person / legs): one band per sense, side by side, each
// badged with its role in the page's language (its number when it has none), so two
// senses never read as one mixed meaning. The 4 cells are dealt round-robin (first
// sense first: 2+2, 2+1+1, 1+1+1+1); images shuffle only within their own band, a
// band's diagram (SVG) always among its cells.
function senseCollage(piles) {
  const badge = (b, i) => {
    const r = KX_ROLE[b.cells[0].role];
    return r ? html`<span class="rk-band-n"><span class="rk-role-cn">${r.cn}</span><span class="rk-role-jp">${r.jp}</span></span>`
      : html`<span class="rk-band-n">${i + 1}</span>`;
  };
  const bands = piles.slice(0, 4).map(p => {
    const svg = p.find(isSvg);
    return { pile: svg ? [svg, ...p.filter(im => im !== svg)] : p, cells: [] };
  });
  for (let k = 0, n = 0; n < 4 && bands.some(b => k < b.pile.length); k++) {
    bands.forEach(b => { if (k < b.pile.length && n < 4) { b.cells.push(b.pile[k]); n++; } });
  }
  return html`<div class="rk-hero rk-hero-split" style="grid-template-columns: repeat(${bands.length}, 1fr)">${
    bands.map((b, i) => html`<div class="rk-band" style="grid-template-rows: repeat(${b.cells.length}, 1fr)" title="${i + 1} · ${b.cells[0].label}">${
      shuffled(b.cells).map(refCell)}${badge(b, i)}</div>`)}</div>`;
}

// /kangxi/ tile. Two states along one gradient: a card WITH referents leads with
// a collage hero + a compact glyph below; a card with NONE yet is glyph-forward —
// the animated glyph IS the hero (no dead dashed box), flipping to collage as
// images get added. The full gallery rides a hidden detail block for Phase 2.
function renderKangxiCard(c) {
  if (c.stub) { return renderStub(c); }
  // № links to the radical's own page (/kangxi/<n>/); the whole tile does too (kxOpen).
  const kx = c.kx ? html`<a class="sc-kx" href="/kangxi/${c.kx}/">${c.kx}</a>` : '';
  const at = c.kx ? html` data-kx="${c.kx}"` : '';
  const readings = html`
        <div class="rk-readings">
          ${readingLine('rk-cn', c.cn, cnSrc(c, false))}
          ${readingLine('rk-jp', c.jp, jpSrc(c, false))}
        </div>`;
  const collage = refCollage(c.referents);
  if (!collage) {
    return html`
    <div class="scard rk-card rk-card-glyph"${at}>
      <div class="rk-herowrap">${kx}
        <div class="rk-hero rk-hero-glyph"><div class="rk-heroglyph">${diagram(c)}</div></div>
      </div>
      <div class="rk-cap">${readings}</div>
    </div>`;
  }
  const imgs = refImages(c.referents).map(im =>
    html`<img class="rk-ref" src="${im.src}" alt="${im.label}" title="${refTitle(im)}">`);
  return html`
    <div class="scard rk-card"${at}>
      <div class="rk-herowrap">${kx}${collage}</div>
      <div class="rk-cap">
        <div class="rk-capglyph">${diagram(c)}</div>
        ${readings}
      </div>
      <div class="rk-detail" hidden><div class="rk-gallery">${imgs}</div></div>
    </div>`;
}

// Page-level CN⇄JP toggle for the radical layout (button lives in the page).
function toggleLang() {
  document.body.classList.toggle('show-jp');
  const b = document.getElementById('langBtn');
  if (b) { b.textContent = document.body.classList.contains('show-jp') ? '中文' : '日本語'; }
}

// A tile's image count: every referent's images (the sort key for "most images first").
const imgCount = c => (c.referents || []).reduce((k, r) => k + (r.images || []).length, 0);

// /kangxi/ second ordering: the 214 radicals as one grid, most images first, ties in
// Kangxi order. Rendered once beside the stroke-count groups and swapped by a body
// class (toggleSort), so the stroke animations' viewport gating keeps working.
function renderByImages(groups) {
  const cards = groups.flatMap(g => g.cards).filter(c => c.kx)
    .sort((a, b) => imgCount(b) - imgCount(a) || a.kx - b.kx);
  const g = { title: '按图片数', sub: 'most images first', cards };
  return html`<div class="rk-sorted">${raw(renderGroup(g))}</div>`;
}

// /kangxi/ third view: only the radicals with a drawing (any SVG: our *-clip.svg and
// Commons diagrams), each tile showing just its drawing(s), in Kangxi order.
function renderDrawings(groups) {
  const cards = groups.flatMap(g => g.cards).filter(c => c.kx)
    .map(c => ({ ...c, referents: (c.referents || [])
      .map(r => ({ ...r, images: (r.images || []).filter(isSvg) })).filter(r => r.images.length) }))
    .filter(c => c.referents.length);
  const g = { title: '只看图示', sub: 'drawings only', cards };
  return html`<div class="rk-drawn">${raw(renderGroup(g))}</div>`;
}

// The three /kangxi/ views are exclusive: by stroke count (no class), most images
// first, drawings only. One saved key remembers which, per viewer.
const SORT_KEY = 'kx:sort';
const VIEWS = { imgs: 'rk-by-imgs', svg: 'rk-svg-only' };
function setView(v) {
  for (const [k, cls] of Object.entries(VIEWS)) { document.body.classList.toggle(cls, k === v); }
  try { localStorage.setItem(SORT_KEY, v || ''); } catch { /* per-viewer only */ }
  const s = document.getElementById('sortBtn');
  if (s) { s.textContent = v === 'imgs' ? '按笔画' : '按图片'; }
  const d = document.getElementById('svgBtn');
  if (d) { d.textContent = v === 'svg' ? '全部' : '图示'; }
}
function toggleSort(force) {
  setView((force ?? !document.body.classList.contains('rk-by-imgs')) ? 'imgs' : '');
}
function toggleDrawings() {
  setView(document.body.classList.contains('rk-svg-only') ? '' : 'svg');
}

// A click anywhere on a radical tile opens its page — except on its own controls.
function kxOpen(e) {
  if (e.target.closest('a, button')) { return; }
  const t = e.target.closest('[data-kx]');
  if (t) { location.href = `/kangxi/${t.dataset.kx}/`; }
}

function renderGroup(g) {
  const head = g.title
    ? html`<div class="sc-grouphead"><span class="sc-gtitle">${g.title}</span>${g.sub ? html`<span class="sc-gsub">${g.sub}</span>` : ''}</div>`
    : '';
  // /kangxi/ lays its tiles out as a grid ladder; the comparison page stacks rows.
  if (LAYOUT === 'radical') {
    return html`<div class="sc-group">${head}<div class="rk-grid">${g.cards.map(renderKangxiCard)}</div></div>`;
  }
  return html`<div class="sc-group">${head}${g.cards.map(renderCard)}${wordStrip(g.words)}</div>`;
}

// A group's words (an add-on deck lists each level's vocab under its glyph cards).
function wordStrip(words) {
  if (!words || !words.length) { return ''; }
  return html`
    <div class="sc-words">${words.map(w => html`
      <span class="sc-word" title="${w.gloss || ''}"><span class="sc-word-s">${w.surface}</span>${
        w.reading && w.reading !== w.surface ? html`<span class="sc-reading">${w.reading}</span>` : ''}<span class="sc-word-g en">${w.gloss || ''}</span></span>`)}
    </div>`;
}

// The one HanziWriter.create call for the site: colours, speed, and the self-hosted
// APL data loader in ONE place, so the grid lifecycle (initHanzi) and the JP focus
// pane (focus.fcHanzi) can't drift on options — they were copy-pasted into two
// files, which is where the /jp/ writer leak was born. `sz` sizes the SVG; `opts`
// overrides per-caller (the focus pane pins its own padding). Callers own the loop and
// (for the grid) the IntersectionObserver; this owns only the create contract.
function hzCreate(el, char, sz, opts) {
  const navy = getComputedStyle(document.documentElement)
    .getPropertyValue('--navy').trim() || '#1E2A4A';
  return HanziWriter.create(el, char, {
    width: sz, height: sz, padding: sz * 0.09,
    strokeColor: navy, outlineColor: '#D8D2C4', showOutline: true,
    strokeAnimationSpeed: 1, delayBetweenStrokes: 240,
    charDataLoader: (c, onComplete) =>
      fetch(`/shared/hanzi-data/${c}.json`).then(r => r.json()).then(onComplete),
    ...(opts || {}),
  });
}

// Data-driven stroke-order animation for character cards (`animated: true`).
// Self-hosted: lib in shared/vendor, per-char data in shared/hanzi-data (APL).
// Root-absolute, so it resolves from any page depth (the add-on pages included).
function initHanzi() {
  if (typeof HanziWriter === 'undefined') { return; }
  const nodes = document.querySelectorAll('.sc-hw');
  if (!nodes.length) { return; }
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const writers = new Map();
  const build = (el) => {
    // /kangxi/ tiles get a generous caption glyph; HanziWriter sizes the SVG inline
    // (beating CSS), so the size must be set here, not in the stylesheet.
    // .cf-hw = a confusable member tile, .gl-hw = the /glyph/ dossier hero — both want
    // to be big enough that a stroke-level difference (己/已/巳) is actually legible.
    const sz = el.closest('.rk-heroglyph') ? 200
             : el.classList.contains('gl-hw') ? 148
             : el.classList.contains('cf-hw') ? 132
             : el.closest('.rk-capglyph') ? 104 : 112;
    const w = hzCreate(el, el.dataset.char, sz);
    writers.set(el, w);
    if (!reduce) { w.loopCharacterAnimation(); }
    return w;
  };
  // HanziWriter loops each glyph on its own rAF with NO offscreen culling, so the
  // 214-tile grid would run every animation at once and swamp the main thread. Gate
  // to the viewport: build lazily on approach, pause on exit, resume on return —
  // active loops stay bounded to what's actually visible.
  const io = new IntersectionObserver((entries) => {
    entries.forEach(e => {
      const w = writers.get(e.target);
      if (e.isIntersecting) {
        if (!w) { build(e.target); }
        else if (!reduce) { w.resumeAnimation(); }
      } else if (w && !reduce) {
        w.pauseAnimation();
      }
    });
  }, { rootMargin: '300px 0px' });
  nodes.forEach(el => io.observe(el));
}

// Auto-load when a page provides <div id="cards" data-src>. Pages that reuse
// renderCard()/initHanzi() directly (e.g. /graph/) simply omit #cards.
const host = document.getElementById('cards');
if (host) {
  LAYOUT = host.dataset.layout || '';
  if (LAYOUT === 'radical') { host.classList.add('rk-host'); }  // break the tile grid out wider
  fetch(host.dataset.src)
    .then(r => r.json())
    .then(d => {
      host.innerHTML = d.groups.map(renderGroup).join('')
        + (LAYOUT === 'radical' ? renderByImages(d.groups) + renderDrawings(d.groups) : '');
      if (LAYOUT === 'radical') {
        host.addEventListener('click', kxOpen);
        let saved = '';
        try { saved = localStorage.getItem(SORT_KEY) || ''; } catch { /* per-viewer only */ }
        setView(saved in VIEWS ? saved : '');
      }
      initHanzi();
    });
}
