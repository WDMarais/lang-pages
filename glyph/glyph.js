// /glyph/ — single-endpoint DOSSIER. You give it one glyph; it gives you the view that
// glyph deserves. Deliberately NOT the graph/ladder projection: no tier index, no ego
// spiral, no browsing. One endpoint, everything the data layer knows about it, in the
// order you actually want it — what it looks like, what it's confused with, what it's
// made of, what it builds, what it means, and which assets exist.
//
// Addressable: /glyph/#己 — so a dossier is linkable, back/forward works, and the box is
// just another way to set the hash.

let G = null;

loadGraph().then(g => {
  G = g;
  window.addEventListener('hashchange', route);
  const box = document.getElementById('q');
  box.addEventListener('keydown', e => { if (e.key === 'Enter') { submit(box.value); } });
  document.getElementById('go').addEventListener('click', () => submit(box.value));
  document.getElementById('examples').addEventListener('click', e => {
    const b = e.target.closest('[data-goto]');
    if (b) { location.hash = encodeURIComponent(b.dataset.goto); }
  });
  renderGrid();
  route();
});

// ── the grid ────────────────────────────────────────────────────────────────────
// Every glyph node as a small cell (glyph + reading), grouped by stroke count. Only one
// dossier is open at a time: it opens in place, under the row of the cell you tapped,
// so the grid stays the map and the dossier is the one thing you're looking at. A
// frontier glyph (no card of its own yet, only named as a part) is shown greyed out.
const cellOf = {};   // glyph → its cell
function renderGrid() {
  const grid = document.getElementById('grid');
  const glyphs = G.nodes.filter(n => n.kind === 'glyph')
    .sort((a, b) => (a.strokes || 99) - (b.strokes || 99) || a.glyph.codePointAt(0) - b.glyph.codePointAt(0));
  const groups = new Map();
  glyphs.forEach(n => {
    const k = n.strokes || 0;
    if (!groups.has(k)) { groups.set(k, []); }
    groups.get(k).push(n);
  });
  const frag = document.createDocumentFragment();
  for (const [k, ns] of groups) {
    const h = document.createElement('div');
    h.className = 'gl-grid-h';
    h.innerHTML = k ? html`${k} 画<span class="en"> · ${k} stroke${k > 1 ? 's' : ''}</span><span class="gl-grid-n">${ns.length}</span>`
      : html`画数未知<span class="en"> · no stroke data yet</span><span class="gl-grid-n">${ns.length}</span>`;
    frag.appendChild(h);
    for (const n of ns) {
      const f = n.frontier ? null : gdFacts(G, n.glyph);
      const b = document.createElement('button');
      b.type = 'button';
      b.className = `gl-cell${n.frontier ? ' frontier' : ''}`;
      b.dataset.cell = n.glyph;
      b.title = n.frontier ? `${n.glyph} · frontier (no card yet)` : `${n.glyph} · ${f.gloss}`;
      b.innerHTML = html`<span class="gl-cell-g">${glyphFace(n.glyph)}</span><span class="gl-cell-r">${f ? (f.py || f.kana) : ''}</span>`;
      cellOf[n.glyph] = b;
      frag.appendChild(b);
    }
  }
  grid.appendChild(frag);
  const real = glyphs.filter(n => !n.frontier).length;
  document.getElementById('grid-head').innerHTML = html`
    <span>${glyphs.length} 字</span><span class="en"> · ${real} with a card, ${glyphs.length - real} frontier (greyed: named as a part, no card yet)</span>`;
  grid.addEventListener('click', e => {
    const c = e.target.closest('[data-cell]');
    if (!c) { return; }
    // tapping the open cell closes it
    if (c.classList.contains('on')) { history.pushState(null, '', location.pathname); route(); }
    else { go(`g:${c.dataset.cell}`); }   // the id, not the surface: 鱼 is a word too
  });
  let t = 0;
  addEventListener('resize', () => { clearTimeout(t); t = setTimeout(placeOpen, 120); });
}

// Put the open dossier after the last cell in the selected cell's row (or at the top of
// the grid for a word / absent / ambiguous lookup, which has no cell).
let openGlyph = null;
function placeOpen() {
  const panel = document.getElementById('gl-open');
  const grid = document.getElementById('grid');
  const cell = openGlyph && cellOf[openGlyph];
  if (!cell) { grid.prepend(panel); return; }
  panel.remove();                       // measure the rows without the panel in them
  let last = cell;
  for (let s = cell.nextElementSibling; s && s.classList.contains('gl-cell') && s.offsetTop === cell.offsetTop; s = s.nextElementSibling) {
    last = s;
  }
  last.after(panel);
}

function setOpen(glyph, show) {
  const panel = document.getElementById('gl-open');
  if (openGlyph && cellOf[openGlyph]) { cellOf[openGlyph].classList.remove('on'); }
  openGlyph = glyph;
  if (glyph && cellOf[glyph]) { cellOf[glyph].classList.add('on'); }
  panel.hidden = !show;
  if (!show) { return; }
  placeOpen();
  const cell = glyph && cellOf[glyph];
  (cell || panel).scrollIntoView({ block: 'start', behavior: 'smooth' });
}

function submit(v) {
  const q = (v || '').trim();
  if (q) { location.hash = encodeURIComponent(q); }
}

// go(target) — target is a node id (g:己 / w:可不@cn) or a bare glyph.
function go(target) {
  location.hash = encodeURIComponent(target);
}

function route() {
  const raw = decodeURIComponent((location.hash || '').replace(/^#/, '')).trim();
  const box = document.getElementById('q');
  if (!raw) { box.value = ''; setOpen(null, false); return; }
  box.value = raw;
  const r = resolve(raw);
  render(r);
  setOpen(r.node && r.node.kind === 'glyph' ? r.node.glyph : null, true);
}

// ── resolution ──────────────────────────────────────────────────────────────────
// Generous on input: a node id, a bare glyph, or a word surface. Reports honestly
// which state we landed in — real / frontier / ambiguous / absent — because "absent"
// is a real and useful answer for an authoring probe, not an error.
//
// A bare SURFACE is not an identity: 大人 is BOTH w:大人@jp (おとな) and w:大人@cn
// (dàrén) — the homograph fork the word-node ids exist to keep apart. Silently
// preferring one audience would hide the other from anyone typing the surface. So we
// gather every candidate and, if more than one survives, we ASK rather than guess.
// Stated generally (not as an audience special-case) it also covers the collision
// waiting to happen: a one-char word that shares its surface with a glyph node.
function candidates(q) {
  if (G.byId[q]) { return [G.byId[q]]; }               // an explicit id is already an identity
  const out = [];
  if (G.byGlyph[q]) { out.push(G.byGlyph[q]); }        // bare glyph → g:X
  for (const aud of ['cn', 'jp']) {                // surface → w:X@aud, every audience
    const n = G.byId[`w:${q}@${aud}`];
    if (n) { out.push(n); }
  }
  return out;
}

function resolve(q) {
  const cs = candidates(q);
  if (cs.length === 1) { return { state: nodeState(cs[0]), node: cs[0], id: cs[0].id }; }
  if (cs.length > 1) { return { state: 'ambiguous', q, options: cs }; }

  // nothing carries it — offer its constituent glyphs, which usually DO exist
  const glyphs = [...q].filter(c => G.byGlyph[c]);
  return { state: 'absent', q, glyphs };
}
function nodeState(n) {
  if (n.kind === 'glyph') { return n.frontier ? 'frontier' : 'real'; }
  return 'real';
}

// ── render ──────────────────────────────────────────────────────────────────────
const AUD = { cn: { zh: '中文', en: 'Chinese' }, jp: { zh: '日本語', en: 'Japanese' } };
const KIND = { glyph: { zh: '字', en: 'glyph' }, word: { zh: '词', en: 'word' } };

// One surface, several nodes. Show them ALL and make the user pick — each choice
// navigates to the node's explicit id, so the resulting URL is unambiguous and
// linkable (#w:大人@jp), and the fork is visible rather than silently resolved.
function renderAmbiguous(r) {
  return html`
    <div class="gl-ambig">
      <div class="gl-ambig-head">
        <div class="gl-ambig-glyph">${r.q}</div>
        <div>
          <div class="gl-state ambiguous">歧义<span class="en"> · ${r.options.length} nodes share this surface</span></div>
          <p class="en">A surface isn't an identity — pick the one you mean.</p>
        </div>
      </div>
      <div class="gl-ambig-opts">
        ${r.options.map(n => {
          const isWord = n.kind === 'word';
          const aud = isWord ? AUD[n.audience] : null;
          const k = KIND[n.kind] || { zh: '', en: n.kind };
          const f = isWord ? null : gdFacts(G, n.glyph);
          const reading = isWord ? (n.reading || '') : [f.py, f.kana].filter(Boolean).join(' · ');
          const gloss = isWord ? (n.gloss || '') : f.gloss;
          return html`
            <button class="gl-ambig-opt" data-goto="${n.id}">
              <div class="gl-ao-tags">
                <span class="gl-ao-kind">${k.zh} <span class="en">${k.en}</span></span>
                ${aud ? html`<span class="gl-ao-aud gl-ao-${n.audience}">${aud.zh} <span class="en">${aud.en}</span></span>` : ''}
              </div>
              <div class="gl-ao-surface">${n.glyph || ''}</div>
              ${reading ? html`<div class="gl-ao-reading">${reading}</div>` : ''}
              ${gloss ? html`<div class="gl-ao-gloss en">${gloss}</div>` : ''}
              <div class="gl-ao-id en">${n.id}</div>
            </button>`;
        })}
      </div>
    </div>`;
}

function render(r) {
  const host = document.getElementById('dossier');

  if (r.state === 'ambiguous') {
    host.innerHTML = renderAmbiguous(r);
    document.getElementById('examples').innerHTML = '';
    bindGoto(host);
    return;
  }

  if (r.state === 'absent') {
    host.innerHTML = html`
      <div class="gl-absent">
        <div class="gl-absent-glyph">${r.q}</div>
        <div class="gl-state absent">缺<span class="en"> · absent from the graph</span></div>
        <p class="en">No node carries this. It isn't authored, and nothing composes it.</p>
        ${r.glyphs && r.glyphs.length ? html`
          <div class="gl-try en">its glyphs are in the graph:
            ${r.glyphs.map(g => html` <button class="gl-chip" data-goto="${g}">${glyphFace(g)}</button>`)}
          </div>` : ''}
      </div>`;
    bindGoto(host);
    return;
  }

  const n = r.node;
  const isWord = n.kind === 'word';
  const surface = n.glyph || '';

  host.innerHTML = html`
    ${hero(n, r, isWord, surface)}
    ${renderRefBay(G, n)}
    ${renderConfusable(G, r.id)}
    ${isWord ? wordBody(n) : glyphBody(n, surface)}
    ${examples(n, surface, isWord)}
    ${assets(n, r, isWord)}`;

  // the full comparison card, for a real glyph only (cards3 needs both bindings)
  if (!isWord && r.state === 'real') {
    document.getElementById('examples').innerHTML = renderCard(cardFromNode(G, n));
  } else {
    document.getElementById('examples').innerHTML = '';
  }
  bindConfusable(host, go);
  bindGoto(host);
  initHanzi();
}

function hero(n, r, isWord, surface) {
  const f = isWord ? null : gdFacts(G, surface);
  const reading = isWord ? (n.reading || '') : [f.py, f.kana].filter(Boolean).join(' · ');
  const gloss = isWord ? (n.gloss || '') : f.gloss;
  const animated = !isWord && n.media && n.media.animated;
  const tier = isWord ? 'word · 词' : (n.frontier ? 'frontier · 前沿' : `${n.tier} · ${({ stroke: '笔画', component: '部件', char: '字' })[n.tier] || ''}`);
  // a word plays its whole-word clip from its own bank: JP romaji or CN pinyin base
  const wordSrc = !isWord ? null
    : n.jpAudioKey ? `/audio/jp/${n.jpAudioKey}.mp3`
    : n.cnAudioKey ? `/audio/cn/${n.cnAudioKey}.mp3` : null;

  return html`
    <div class="gl-hero">
      <div class="gl-hero-art">
        ${animated ? html`<div class="gl-hw sc-hw" data-char="${surface}"></div>`
             : html`<div class="gl-hero-glyph${[...surface].length > 1 ? ' multi' : ''}">${surface}</div>`}
      </div>
      <div class="gl-hero-facts">
        <div class="gl-state ${r.state}">${r.state === 'frontier'
          ? html`前沿<span class="en"> · frontier</span>`
          : html`在图<span class="en"> · in graph</span>`}</div>
        <div class="gl-tier en">${tier}</div>
        ${reading ? html`<div class="gl-reading">${reading}${wordSrc
          ? html`<button class="vplay sc-play" style="margin-left:.5rem" data-src="${wordSrc}" aria-label="play">▶</button>`
          : ''}</div>` : ''}
        ${gloss ? html`<div class="gl-gloss en">${gloss}</div>` : ''}
        <div class="gl-id en">${r.id}</div>
      </div>
    </div>`;
}

// The referent — the thing the glyph POINTS AT — is rendered above by the shared 义
// bay (renderRefBay): image + label + per-sense readings, the concrete-referent anchor
// ("a picture-and-sound of an elephant IS the referent", not a gloss). It used to live
// here as a plain 所指 text row; it now shares one surface with /graph/'s #referent bay.
function glyphBody(n, surface) {
  const P = G.parts[surface] || [];
  const A = G.appears[surface] || [];
  const vars = n.variants || [];
  // a part's job in THIS char (composition-roles.json): its chip says 义 + what it means,
  // 声 + how it sounds, or 形 (shape only). 预 is not "spear + head": 予 gives yù.
  const partNote = p => roleNote(G.roleOf[`${p}>${surface}`], p);
  const usedNote = c => roleNote(G.roleOf[`${surface}>${c}`], c, surface);
  const usedRole = c => G.roleOf[`${surface}>${c}`];
  const typed = P.some(p => G.roleOf[`${p}>${surface}`]) || A.some(usedRole);

  return html`
    <div class="gl-rels">
      ${relRow('部件', 'built from', P, 'nothing decomposes it — it is a primitive here', partNote)}
      ${A.some(usedRole) ? appearsByRole(A, usedRole, usedNote)
        : relRow('出现于', 'appears in', A, 'nothing in the graph is built from it yet', usedNote)}
      ${vars.length ? relRow('异体', 'variant forms', vars, '') : ''}
      ${typed ? html`<div class="gl-role-key">${Object.values(ROLES).map((r, i) => html`${i ? ' · ' : ''}<span>
        <span class="gl-role ${r.cls}">${r.mark}</span> ${r.zh}<span class="en"> ${r.en}</span></span>`)}</div>` : ''}
    </div>`;
}

// 出现于, split by what this glyph does in each char. 灬 is the fire in 烝 but only
// legs in 馬, so one undivided "appears in" list would claim a family that isn't one.
function appearsByRole(A, roleOfChar, noteOf) {
  const groups = [...Object.keys(ROLES), ''].map(k => [k, A.filter(c => (roleOfChar(c) || '') === k)])
    .filter(([, cs]) => cs.length);
  return html`
    <div class="gl-rel">
      <div class="gl-rel-label"><span>出现于</span><span class="en">appears in</span></div>
      <div class="gl-rel-body gl-by-role">
        ${groups.map(([k, cs]) => html`
          <div class="gl-role-group">
            <span class="gl-role-group-h">${k ? html`<span class="gl-role ${ROLES[k].cls}">${ROLES[k].mark}</span> ${ROLES[k].zh}`
              : html`还没标<span class="en"> not typed yet</span>`}</span>
            ${cs.map(c => chipFor(c, noteOf))}
          </div>`)}
      </div>
    </div>`;
}

// The caption under a part chip. `part` plays `role` in some char; on the parts row we
// say what the part brings (its meaning or its sound), on the appears-in row (`asPart`
// set) we say what this glyph does in the char it builds, plus that char's sound.
function roleNote(role, g, asPart) {
  if (!role) { return ''; }
  const f = gdFacts(G, g);
  const short = s => (s || '').split(/[;,]/)[0].replace(/\s*\(.*?\)\s*/g, '').replace(/^to /, '').trim();
  const r = ROLES[role];
  if (!r) { return ''; }
  const mark = html`<span class="gl-role ${r.cls}">${r.mark}</span>`;
  if (role === 'phonetic') { return html`${mark}${f.py}`; }
  if (role === 'semantic' || role === 'semantic:orig') {
    // 古: the part as it meant when it gave the char its sense (预 ← 頁 head, not page)
    const gloss = role === 'semantic:orig' ? (f.origGloss || f.gloss) : f.gloss;
    return asPart ? mark : html`${mark}<span class="en">${short(gloss)}</span>`;
  }
  return mark;
}

function wordBody(n) {
  const parts = [...(n.glyph || '')].filter(c => G.byGlyph[c]);
  return html`
    <div class="gl-rels">
      ${relRow('部件', 'written with', parts, '')}
      ${n.okurigana ? html`
        <div class="gl-rel">
          <div class="gl-rel-label"><span>送假名</span><span class="en">okurigana</span></div>
          <div class="gl-rel-body"><span class="gl-ref">${n.okurigana}</span></div>
        </div>` : ''}
    </div>`;
}

// 例句: the sentences (data/sentences.json) that use this node; for a glyph, also those
// using a word written with it (鱼 → 鱼头做汤). The node's surface is marked in each. A
// lesson's sentence names its class page.
const LESSONS = { l07: { href: '/class/l07-can-ting/', zh: '第七课' } };
const EX_MAX = 8;
// the /graph/sentences/ set a sentence belongs to (lens.js setOf)
const lensSet = s => (s.src ? s.src.replace(/^lesson:/, '') : `kangxi-${s.lang}`);
function examples(n, surface, isWord) {
  const seen = new Set();
  const via = isWord ? [] : (G.vocabOf[n.id] || []).filter(w => w.audience === 'cn').map(w => w.id);
  const sents = [n.id, ...via].flatMap(id => G.sentOf[id] || []).filter(s => !seen.has(s.id) && seen.add(s.id));
  if (!sents.length) { return ''; }
  // mark by the sentence's links: the node itself whole, a word written with it at the glyph
  const hits = { [n.id]: true, ...Object.fromEntries(via.map(id => [id, surface])) };
  const tag = s => {
    const l = LESSONS[(s.src || '').replace(/^lesson:/, '')];
    return l ? html` <a class="gl-ex-src" href="${l.href}">${l.zh}</a>` : '';
  };
  const row = s => html`
    <li class="gl-ex gl-ex-${s.lang}"><div class="gl-ex-t">${gdSentHtml(s, hits)}${tag(s)}</div>
      ${s.en ? html`<div class="gl-ex-en en">${s.en}</div>` : ''}</li>`;
  return html`
    <div class="gl-rel gl-examples">
      <div class="gl-rel-label"><span>例句</span><span class="en">example sentences</span>
        <a class="gl-ex-lens" href="/graph/sentences/#${lensSet(sents[0])}/${encodeURIComponent(n.id)}">句图 →</a></div>
      <div class="gl-rel-body">
        <ul class="gl-ex-list">${sents.slice(0, EX_MAX).map(row)}</ul>
        ${sents.length > EX_MAX ? html`<details><summary class="en">${sents.length - EX_MAX} more</summary>
          <ul class="gl-ex-list">${sents.slice(EX_MAX).map(row)}</ul></details>` : ''}
      </div>
    </div>`;
}

function chipFor(g, noteOf) {
  const note = noteOf ? noteOf(g) : '';
  const fr = G.byGlyph[g] && G.byGlyph[g].frontier ? ' frontier' : '';
  return note
    ? html`<button class="gl-chip gl-chip-noted${fr}" data-goto="${g}">${glyphFace(g)}<span class="gl-chip-note">${note}</span></button>`
    : html`<button class="gl-chip${fr}" data-goto="${g}">${glyphFace(g)}</button>`;
}

function relRow(zh, en, glyphs, emptyNote, noteOf) {
  if (!glyphs.length && !emptyNote) { return ''; }
  const chip = g => chipFor(g, noteOf);
  return html`
    <div class="gl-rel">
      <div class="gl-rel-label"><span>${zh}</span><span class="en">${en}</span></div>
      <div class="gl-rel-body">
        ${glyphs.length
          ? glyphs.map(chip)
          : html`<span class="gl-none en">${emptyNote}</span>`}
      </div>
    </div>`;
}

// assets: what actually exists for this node. An authoring probe wants to see the
// GAPS (no stroke data, no audio) as plainly as the hits.
function assets(n, r, isWord) {
  const rows = [];
  if (!isWord) {
    rows.push(['stroke data', n.media && n.media.animated ? 'hanzi-writer' : null]);
    rows.push(['image', n.media && n.media.image ? n.media.image : null]);
    rows.push(['cn audio', n.cnAudioKey ? `/audio/cn/${n.cnAudioKey}.mp3` : null]);
    rows.push(['jp audio', n.jpAudioKey ? `/audio/jp/${n.jpAudioKey}.mp3` : null]);
  } else {
    rows.push(['reading', n.reading || null]);
    if (n.audience === 'jp') { rows.push(['jp audio', n.jpAudioKey ? `/audio/jp/${n.jpAudioKey}.mp3` : null]); }
    if (n.audience === 'cn') { rows.push(['cn audio', n.cnAudioKey ? `/audio/cn/${n.cnAudioKey}.mp3` : null]); }
  }
  return html`
    <div class="gl-assets">
      <div class="gl-assets-label en">assets</div>
      <div class="gl-assets-grid">
        ${rows.map(([k, v]) => html`
          <div class="gl-asset${v ? '' : ' missing'}">
            <span class="gl-asset-k en">${k}</span>
            <span class="gl-asset-v en">${v || '—'}</span>
          </div>`)}
      </div>
    </div>`;
}

function bindGoto(root) {
  root.querySelectorAll('[data-goto]').forEach(el => {
    if (el.classList.contains('cf-member')) { return; }   // confusable panel binds its own
    el.addEventListener('click', () => go(el.dataset.goto));
  });
}
