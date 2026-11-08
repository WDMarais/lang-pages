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
  wireGrid();
  route();
});

// ── the grid ────────────────────────────────────────────────────────────────────
// Every glyph node as a small cell (glyph + reading). A LENS picks which glyphs show and
// how they're grouped: all of them by stroke count, a lesson's, the ones built from one
// part, the 214 Kangxi radicals. Only one dossier is open at a time: it opens in place,
// under the row of the cell you tapped, so the grid stays the map and the dossier is
// the one thing you're looking at. A frontier glyph (no card of its own yet, only named
// as a part) is shown greyed out.
//
// URL: #<node> as before (#g:清, #月, #可不), optionally with the lens in front:
// #lens=part:氵&g:清. Both halves are linkable on their own.

const LESSONS = { l07: { href: '/class/l07-can-ting/', zh: '第七课', en: 'Lesson 7' } };
const byStrokes = (a, b) => (G.byGlyph[a].strokes || 99) - (G.byGlyph[b].strokes || 99) || a.codePointAt(0) - b.codePointAt(0);
const band = (n, cuts) => cuts.find(c => n >= c);

// glyphs used by a lesson's lines, with how many lines use each
function lessonGlyphs(id) {
  const count = {};
  for (const n of G.nodes) {
    if (n.kind !== 'sentence' || n.src !== `lesson:${id}`) { continue; }
    const seen = new Set();
    // every character the line writes that the graph has, linked or not (的 吗 are
    // deliberately left unlinked as words, but they are still characters it uses)
    for (const t of n.seg || [{ t: n.text }]) {
      [...t.t].forEach(c => { if (G.byGlyph[c]) { seen.add(c); } });
    }
    seen.forEach(g => (count[g] = (count[g] || 0) + 1));
  }
  return count;
}

// a part and its folded variant forms, canonical first (氵 → [水, 氵])
function famOf(p) {
  const canon = G.nodes.find(n => n.kind === 'glyph' && (n.variants || []).includes(p));
  return canon ? [canon.glyph, ...canon.variants] : [p, ...((G.byGlyph[p] || {}).variants || [])];
}

// lens → { head: html, groups: [{ zh, en, cells: [glyph] }], badge?(glyph), opens?(glyph), jp?(glyph) }
// `opens` marks an index lens, whose cells open another lens instead of a dossier.
// `jp` draws a cell as Japanese has it: {face, reading, title} (the 日本 lens).
const LENS = {
  '': () => {
    const all = G.nodes.filter(n => n.kind === 'glyph').map(n => n.glyph).sort(byStrokes);
    const real = all.filter(g => !G.byGlyph[g].frontier).length;
    const groups = new Map();
    all.forEach(g => { const k = G.byGlyph[g].strokes || 0; groups.set(k, [...(groups.get(k) || []), g]); });
    return {
      head: html`${all.length} 字<span class="en"> · ${real} with a card, ${all.length - real} frontier (greyed: named as a part, no card yet)</span>`,
      groups: [...groups].map(([k, cells]) => k
        ? { zh: `${k} 画`, en: `${k} stroke${k > 1 ? 's' : ''}`, cells }
        : { zh: '画数未知', en: 'no stroke data yet', cells }),
    };
  },
  kangxi: () => {
    const rads = G.nodes.filter(n => n.kind === 'glyph' && n.kangxi).sort((a, b) => a.kangxi - b.kangxi);
    const groups = new Map();
    rads.forEach(n => { const k = n.strokes || 0; groups.set(k, [...(groups.get(k) || []), n.glyph]); });
    return {
      head: html`康熙部首 ${rads.length}<span class="en"> · the 214 Kangxi radicals in radical order, by the strokes of the form shown; the number is its radical number</span>`,
      groups: [...groups].sort((a, b) => (a[0] || 99) - (b[0] || 99)).map(([k, cells]) => ({ zh: `${k} 画`, en: `${k} stroke${k > 1 ? 's' : ''}`, cells })),
      badge: g => G.byGlyph[g].kangxi,
    };
  },
  lesson: id => {
    const count = lessonGlyphs(id);
    const l = LESSONS[id] || { zh: id, en: id };
    const cuts = [5, 2, 1];
    const label = { 5: ['五句以上', 'in 5 or more lines'], 2: ['两到四句', 'in 2 to 4 lines'], 1: ['一句', 'in one line'] };
    const all = Object.keys(count).sort((a, b) => count[b] - count[a] || byStrokes(a, b));
    return {
      head: html`${l.zh} ${all.length} 字<span class="en"> · every character ${l.en}'s lines use, the most used first</span>
        ${LESSONS[id] ? html` <a class="gl-lens-link" href="${l.href}">${l.zh} →</a>` : ''}`,
      groups: cuts.map(c => ({ zh: label[c][0], en: label[c][1], cells: all.filter(g => band(count[g], cuts) === c) })),
      badge: g => count[g],
    };
  },
  part: p => {
    if (!p) {   // the index: parts by how many characters they build
      const cuts = [20, 10, 5, 2];
      const parts = Object.keys(G.appears).filter(g => G.byGlyph[g] && G.appears[g].length >= 2)
        .sort((a, b) => G.appears[b].length - G.appears[a].length || byStrokes(a, b));
      return {
        head: html`部件 ${parts.length}<span class="en"> · parts that build two or more characters, by how many; tap one to see them</span>`,
        groups: cuts.map((c, i) => ({ zh: `${c}${i ? `–${cuts[i - 1] - 1}` : '+'} 个字`, en: `builds ${c}${i ? `–${cuts[i - 1] - 1}` : '+'}`,
          cells: parts.filter(g => band(G.appears[g].length, cuts) === c) })),
        badge: g => G.appears[g].length, opens: g => `part:${g}`,
      };
    }
    // a folded variant builds what its canonical builds: 清 is recorded as 水 + 青, and
    // 氵 is 水's variant, so the 氵 lens and the 水 lens show the same family
    const fam = famOf(p);
    const roleIn = c => fam.map(f => G.roleOf[`${f}>${c}`]).find(Boolean) || '';
    const A = [...new Set(fam.flatMap(f => G.appears[f] || []))].sort(byStrokes);
    const groups = [...Object.keys(ROLES), ''].map(k => ({
      zh: k ? `${ROLES[k].mark} ${ROLES[k].zh}` : '还没标', en: k ? ROLES[k].en : 'role not typed yet',
      cells: A.filter(c => roleIn(c) === k),
    }));
    return {
      head: html`<span class="gl-lens-part">${glyphFace(p)}</span> 在 ${A.length} 个字里<span class="en"> · the characters built from ${p}, by what it does in each</span>`,
      groups: [{ zh: '部件', en: fam.length > 1 ? 'the part and its variant forms' : 'the part', cells: fam.filter(f => G.byGlyph[f]) }, ...groups],
    };
  },
};

// ── sound families: a part whose own reading its characters share (青 qīng → 清 请 情) ──
// Guessed from the readings, not authored: a character that sounds like its part (same
// syllable, tone aside) or is marked 表音 joins the family; one that only rhymes with it
// is shown apart, since a rhyme is often a coincidence. A family needs at least one
// same-sound or marked member. One-stroke parts (一 丨) are left out: their matches are all chance.
const plainPy = r => /^[a-zāáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜü]+$/.test(r || '')
  ? r.replace(/[ǖǘǚǜü]/g, 'v').normalize('NFD').replace(/[̀-ͯ]/g, '') : '';
function finalOf(s) {
  let [, i, f] = s.match(/^(zh|ch|sh|[bpmfdtnlgkhjqxrzcsyw]?)(.*)$/);
  if (['z', 'c', 's', 'zh', 'ch', 'sh', 'r'].includes(i) && f === 'i') { return 'ɨ'; }   // zi/shi's -i is not yi's
  if ('jqxy'.includes(i) && i && f.startsWith('u')) { f = `v${f.slice(1)}`; }           // ju = jü
  if (i === 'y' && !/^[iv]/.test(f)) { f = `i${f}`; }                                    // ya = ia
  if (i === 'w' && !f.startsWith('u')) { f = `u${f}`; }                                  // wa = ua
  return f;
}
let soundCache = null;
function soundFamilies() {
  if (soundCache) { return soundCache; }
  const py = g => plainPy(gdFacts(G, g).py);
  soundCache = {};
  for (const n of G.nodes) {
    if (n.kind !== 'glyph' || n.frontier || (n.strokes || 0) < 2) { continue; }
    const fam = famOf(n.glyph);
    if (fam[0] !== n.glyph) { continue; }              // a variant's family is its canonical's
    const s = py(n.glyph);
    if (!s) { continue; }
    const A = [...new Set(fam.flatMap(f => G.appears[f] || []))].sort(byStrokes);
    const marked = c => fam.some(f => G.roleOf[`${f}>${c}`] === 'phonetic');
    const same = A.filter(c => py(c) === s);
    const drift = A.filter(c => py(c) !== s && marked(c));   // marked 表音, reading has moved on (丁 → 打)
    const rhyme = A.filter(c => !same.includes(c) && !drift.includes(c) && py(c) && finalOf(py(c)) === finalOf(s));
    const size = same.length + drift.length + rhyme.length;
    if (same.length + drift.length && size >= 2) {
      const kin = [...same, ...drift, ...rhyme];
      soundCache[n.glyph] = { py: gdFacts(G, n.glyph).py, same, drift, rhyme, size, other: A.filter(c => !kin.includes(c)) };
    }
  }
  return soundCache;
}

LENS.sound = p => {
  const F = soundFamilies();
  if (!p) {
    const parts = Object.keys(F).sort((a, b) => F[b].size - F[a].size || byStrokes(a, b));
    return {
      head: html`声旁 ${parts.length}<span class="en"> · parts whose characters sound like the part itself, guessed from the readings; tap one to see its family</span>`,
      groups: [{ zh: '声旁', en: 'sound parts', cells: parts }],
      badge: g => F[g].size, opens: g => `sound:${g}`,
    };
  }
  const f = F[famOf(p)[0]] || { py: gdFacts(G, p).py, same: [], drift: [], rhyme: [], other: [] };
  return {
    head: html`<span class="gl-lens-part">${glyphFace(p)}</span> ${f.py}<span class="en"> · characters built from ${p}, by whether they sound like it (guessed from the readings)</span>
      <a class="gl-lens-link" data-lens="part:${p}" href="#lens=part:${p}">⊞ 部件 ${p} →</a>`,
    groups: [
      { zh: '声旁', en: 'the part', cells: famOf(p).filter(g => G.byGlyph[g]) },
      { zh: `同音 ${f.py}`, en: 'same syllable, tone aside', cells: f.same },
      { zh: '标为表音', en: 'marked as taking its sound from the part; the reading has since moved', cells: f.drift },
      { zh: '同韵', en: 'same rhyme only: may be a coincidence', cells: f.rhyme },
      { zh: '不同音', en: 'sounds unlike it', cells: f.other },
    ],
  };
};

// ── look-alikes: the authored confusable clusters, one group each ──
// BASIS (visual / phonetic / semantic → 形近 / 音近 / 义近) comes from shared/confusable.js
LENS.alike = () => {
  const cs = Object.values(G.clusters).filter(c => c.type !== 'cognate')
    .map(c => ({ c, cells: c.members.filter(m => m.startsWith('g:') && G.byId[m]).map(m => m.slice(2)) }))
    .filter(x => x.cells.length >= 2);
  const order = Object.keys(BASIS);
  cs.sort((a, b) => order.indexOf(a.c.basis) - order.indexOf(b.c.basis));
  return {
    head: html`易混 ${cs.length} 组<span class="en"> · authored look-alike sets; open one to see how to tell them apart</span>`,
    groups: cs.map(({ c, cells }) => {
      const b = BASIS[c.basis] || { zh: '易混', en: 'confusable' };
      return { zh: `${b.zh} ${cells.join(' ')}`, en: b.en, cells };
    }),
  };
};

// ── differs in Japanese: written another way (两 → 両), or meaning something else (调 → 調べる) ──
LENS.jp = () => {
  const jpForm = g => { const b = G.bindById[`b:${g}@jp`]; return b && b.form ? b.form.glyph : ''; };
  const jpSense = g => ((G.byGlyph[g] || {}).senses || []).some(s => s.jp && !s.cn);
  const all = G.nodes.filter(n => n.kind === 'glyph' && !n.frontier).map(n => n.glyph).sort(byStrokes);
  const form = all.filter(jpForm), sense = all.filter(jpSense);
  return {
    head: html`日本 ${new Set([...form, ...sense]).size} 字<span class="en"> · characters Japanese writes differently or uses for another meaning; shown as Japanese writes and reads them; the corner shows the Chinese form when it differs</span>`,
    groups: [
      { zh: '字形、意思都不同', en: 'both form and meaning differ', cells: form.filter(jpSense) },
      { zh: '字形不同', en: 'Japanese writes it differently', cells: form.filter(g => !jpSense(g)) },
      { zh: '意思不同', en: 'same form, another meaning in Japanese', cells: sense.filter(g => !jpForm(g)) },
    ],
    // the cell is the Japanese side: its form, its kana, in a Japanese font; 中 in the corner
    jp: g => {
      const b = G.bindById[`b:${g}@jp`];
      return { face: jpForm(g), reading: (b && b.readings[0]) || '', title: b ? `${b.name} · ${b.gloss}` : '' };
    },
    badge: g => (jpForm(g) ? g : ''),
  };
};

function lensOf(lens) {
  const [k, ...rest] = (lens || '').split(':');
  return (LENS[k] || LENS[''])(rest.join(':'));
}

// the lens bar: fixed lenses, plus the current part when one is picked
function renderLensBar(lens) {
  const chips = [['', '全部', 'all'], ...Object.keys(LESSONS).map(id => [`lesson:${id}`, LESSONS[id].zh, LESSONS[id].en]),
    ['part', '部件', 'by part'], ['sound', '声旁', 'sound families'], ['alike', '易混', 'look-alikes'],
    ['jp', '日本', 'differs in Japanese'], ['kangxi', '康熙', 'Kangxi radicals']];
  if (lens.startsWith('part:')) { chips.push([lens, `部件 ${lens.slice(5)}`, 'this part']); }
  if (lens.startsWith('sound:')) { chips.push([lens, `声旁 ${lens.slice(6)}`, 'this family']); }
  document.getElementById('lens-bar').innerHTML = chips.map(([k, zh, en]) => html`
    <button type="button" class="gl-lens${k === lens ? ' on' : ''}" data-lens="${k}">${zh}<span class="en"> ${en}</span></button>`).join('');
  // on phones the bar is one swipeable row: bring the current chip into it
  const bar = document.getElementById('lens-bar'), on = bar.querySelector('.on');
  if (on && bar.scrollWidth > bar.clientWidth) { bar.scrollLeft = on.offsetLeft - (bar.clientWidth - on.offsetWidth) / 2; }
}

const cellOf = {};   // glyph → its cell in the current lens
let cellOrder = [];  // the lens's openable glyphs, in grid order (‹ › step through these)
let curLens = null;
function renderGrid(lens) {
  curLens = lens;
  renderLensBar(lens);
  const L = lensOf(lens);
  const grid = document.getElementById('grid');
  const panel = document.getElementById('gl-open');
  panel.remove();
  grid.replaceChildren();
  Object.keys(cellOf).forEach(k => delete cellOf[k]);
  const frag = document.createDocumentFragment();
  for (const grp of L.groups) {
    if (!grp.cells.length) { continue; }
    const h = document.createElement('div');
    h.className = 'gl-grid-h';
    h.innerHTML = html`${grp.zh}<span class="en"> · ${grp.en}</span><span class="gl-grid-n">${grp.cells.length}</span>`;
    frag.appendChild(h);
    for (const g of grp.cells) {
      const n = G.byGlyph[g];
      const f = n.frontier ? null : gdFacts(G, g);
      const b = document.createElement('button');
      b.type = 'button';
      b.className = `gl-cell${n.frontier ? ' frontier' : ''}`;
      if (L.opens) { b.dataset.lens = L.opens(g); } else { b.dataset.cell = g; }
      b.title = n.frontier ? `${g} · frontier (no card yet)` : `${g} · ${f.gloss}`;
      const badge = L.badge ? L.badge(g) : '';
      const jp = L.jp && L.jp(g);
      if (jp) { b.lang = 'ja'; b.title = jp.title || b.title; }
      b.innerHTML = html`${badge ? html`<span class="gl-cell-b" lang="zh-CN">${badge}</span>` : ''}<span class="gl-cell-g">${jp && jp.face ? jp.face : glyphFace(g)}</span><span class="gl-cell-r">${jp ? jp.reading : f ? (f.py || f.kana) : ''}</span>`;
      if (!L.opens) { cellOf[g] = b; }
      frag.appendChild(b);
    }
  }
  grid.append(panel, frag);
  cellOrder = Object.keys(cellOf);
  document.getElementById('grid-head').innerHTML = L.head;
}

function wireGrid() {
  const onClick = e => {
    const l = e.target.closest('[data-lens]');
    if (l) { e.preventDefault(); setHash(l.dataset.lens, openTarget()); return; }
    const c = e.target.closest('[data-cell]');
    if (!c) { return; }
    // tapping the open cell closes it; otherwise open by id, not surface (鱼 is a word too)
    setHash(curLens, c.classList.contains('on') ? '' : `g:${c.dataset.cell}`);
  };
  document.getElementById('grid').addEventListener('click', onClick);
  document.getElementById('lens-bar').addEventListener('click', onClick);
  document.getElementById('grid-head').addEventListener('click', onClick);
  document.getElementById('gl-nav').addEventListener('click', e => {
    const b = e.target.closest('button');
    if (!b) { return; }
    if (b.hasAttribute('data-close')) { closeOpen(); } else { step(+b.dataset.step); }
  });
  addEventListener('keydown', e => {
    if (e.altKey || e.ctrlKey || e.metaKey || /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)) { return; }
    if (document.getElementById('gl-open').hidden) { return; }
    if (e.key === 'ArrowLeft') { step(-1); } else if (e.key === 'ArrowRight') { step(1); } else if (e.key === 'Escape') { closeOpen(); } else { return; }
    e.preventDefault();
  });
  let t = 0;
  addEventListener('resize', () => { clearTimeout(t); t = setTimeout(placeOpen, 120); });
}

// ‹ › step to the neighbouring cell in this lens; × closes and returns to the cell
function step(d) {
  const i = cellOrder.indexOf(openGlyph);
  if (i < 0) { return; }
  const g = cellOrder[i + d];
  if (g) { setHash(curLens, `g:${g}`); }
}
function closeOpen() {
  const cell = openGlyph && cellOf[openGlyph];
  setHash(curLens, '');
  if (cell) { cell.scrollIntoView({ block: 'center' }); cell.focus({ preventScroll: true }); }
}
function renderNav() {
  const i = cellOrder.indexOf(openGlyph);
  const [prev, next] = document.querySelectorAll('#gl-nav [data-step]');
  prev.disabled = i <= 0;
  next.disabled = i < 0 || i >= cellOrder.length - 1;
  prev.hidden = next.hidden = i < 0;     // a word / lookup outside the lens: just ×
  document.getElementById('gl-nav-pos').textContent = i < 0 ? '' : `${i + 1} / ${cellOrder.length}`;
}

// Put the open dossier after the last cell in the selected cell's row (or at the top of
// the grid for a word / absent / ambiguous lookup, or a glyph not in this lens).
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
  Object.values(cellOf).forEach(c => c.classList.remove('on'));
  openGlyph = glyph;
  if (glyph && cellOf[glyph]) { cellOf[glyph].classList.add('on'); }
  panel.hidden = !show;
  if (!show) { return; }
  renderNav();
  placeOpen();
  const cell = glyph && cellOf[glyph];
  (cell || panel).scrollIntoView({ block: 'start', behavior: 'smooth' });
}

// ── the hash: [lens=<lens>&]<node> ───────────────────────────────────────────────
function parseHash() {
  const raw = decodeURIComponent((location.hash || '').replace(/^#/, '')).trim();
  const m = raw.match(/^lens=([^&]*)&?(.*)$/);
  return m ? { lens: m[1], target: m[2].trim() } : { lens: '', target: raw };
}
function setHash(lens, target) {
  const h = [lens ? `lens=${lens}` : '', target].filter(Boolean).join('&');
  if (h) { location.hash = encodeURIComponent(h); }
  else { history.pushState(null, '', location.pathname); route(); }
}
const openTarget = () => parseHash().target;

function submit(v) {
  const q = (v || '').trim();
  if (q) { go(q); }
}

// go(target) — target is a node id (g:己 / w:可不@cn) or a bare glyph; the lens stays.
function go(target) {
  setHash(curLens, target);
}

let lensWas = null;
function route() {
  const { lens, target } = parseHash();
  if (lens !== lensWas) {
    const first = lensWas === null;
    lensWas = lens;
    renderGrid(lens);
    if (!target && !first) { document.getElementById('grid-head').scrollIntoView({ block: 'start', behavior: 'smooth' }); }
  }
  const box = document.getElementById('q');
  if (!target) { box.value = ''; setOpen(null, false); return; }
  box.value = target;
  const r = resolve(target);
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

  const bay = renderRefBay(G, n, { heroReadings: true });
  host.innerHTML = html`
    ${hero(n, r, isWord, surface, !bay)}
    ${bay}
    ${renderConfusable(G, r.id)}
    ${isWord ? wordBody(n) : glyphBody(n, surface)}
    ${examples(n, surface, isWord)}
    ${probeData(n, r, isWord)}`;
  bindConfusable(host, go);
  bindGoto(host);
  initHanzi();
}

// The hero: the glyph as each language writes it. One form when CN and JP agree (定),
// two side by side when they don't (节 | 節), each with its own reading and clip.
const playIf = src => (src ? play(src) : '');   // play() is cards3's ▶ button
function heroArt(form, animated, lang) {
  return animated ? html`<div class="gl-hw sc-hw" data-char="${form}" lang="${lang}"></div>`
    : html`<div class="gl-hero-glyph${[...form].length > 1 ? ' multi' : ''}" lang="${lang}">${form}</div>`;
}
// withGloss: only when there is no 义 bay, whose referent label already says it
function hero(n, r, isWord, surface, withGloss) {
  if (isWord) {
    // a word plays its whole-word clip from its own bank: JP romaji or CN pinyin base
    const src = n.jpAudioKey ? `/audio/jp/${n.jpAudioKey}.mp3` : n.cnAudioKey ? `/audio/cn/${n.cnAudioKey}.mp3` : '';
    return html`
      <div class="gl-hero">
        <figure class="gl-form">${heroArt(surface, false, n.audience === 'jp' ? 'ja' : 'zh-CN')}
          <figcaption class="gl-form-cap">${n.reading || ''} ${playIf(src)}</figcaption></figure>
        <div class="gl-hero-facts">${withGloss && n.gloss ? html`<div class="gl-gloss en">${n.gloss}</div>` : ''}</div>
      </div>`;
  }
  const f = gdFacts(G, surface);
  const jb = G.bindById[`b:${surface}@jp`];
  const jpForm = jb && jb.form ? jb.form : null;          // 节 → {glyph: 節, animated}
  const cnSrc = n.cnAudioKey ? `/audio/cn/${n.cnAudioKey}.mp3` : '';
  const jpSrc = n.jpAudioKey ? `/audio/jp/${n.jpAudioKey}.mp3` : '';
  const line = (mark, reading, src) => (reading ? html`<span class="gl-form-line"><span class="gl-form-l">${mark}</span> ${reading} ${playIf(src)}</span>` : '');
  const forms = jpForm
    ? html`
      <figure class="gl-form">${heroArt(surface, n.media && n.media.animated, 'zh-CN')}
        <figcaption class="gl-form-cap">${line('中', f.py, cnSrc)}</figcaption></figure>
      <figure class="gl-form">${heroArt(jpForm.glyph, jpForm.animated, 'ja')}
        <figcaption class="gl-form-cap">${line('日', f.kana, jpSrc)}</figcaption></figure>`
    : html`
      <figure class="gl-form">${heroArt(surface, n.media && n.media.animated, 'zh-CN')}
        <figcaption class="gl-form-cap">${line('中', f.py, cnSrc)}${line('日', f.kana, jpSrc)}</figcaption></figure>`;
  return html`
    <div class="gl-hero">
      <div class="gl-forms">${forms}</div>
      <div class="gl-hero-facts">
        ${r.state === 'frontier' ? html`<div class="gl-state frontier">前沿<span class="en"> · frontier: named as a part, no card yet</span></div>` : ''}
        ${withGloss && f.gloss ? html`<div class="gl-gloss en">${f.gloss}</div>` : ''}
      </div>
    </div>`;
}

// The referent — the thing the glyph POINTS AT — is rendered above by the shared 义
// bay (renderRefBay): image + label + per-sense readings, the concrete-referent anchor
// ("a picture-and-sound of an elephant IS the referent", not a gloss). It used to live
// here as a plain 所指 text row; it now shares one surface with /graph/'s #referent bay.
function glyphBody(n, surface) {
  const P = G.parts[surface] || [];
  // a folded variant (艹, 氵) has no edges of its own: it appears where its canonical's
  // edge records it as the drawn form
  const canon = G.nodes.find(m => m.kind === 'glyph' && (m.variants || []).includes(surface));
  const A = canon ? (G.appears[canon.glyph] || []).filter(c => G.drawnAs[`${canon.glyph}>${c}`] === surface)
    : G.appears[surface] || [];
  const vars = n.variants || [];
  const drawn = p => G.drawnAs[`${p}>${surface}`] || p;      // 节's part shows (and opens) as 艹, not 艸
  // a part's job in THIS char (composition-roles.json): its chip says 义 + what it means,
  // 声 + how it sounds, or 形 (shape only). 预 is not "spear + head": 予 gives yù.
  const partNote = p => roleNote(G.roleOf[`${p}>${surface}`], p);
  const usedNote = c => roleNote(G.roleOf[`${surface}>${c}`], c, surface);
  const usedRole = c => G.roleOf[`${surface}>${c}`];
  const typed = P.some(p => G.roleOf[`${p}>${surface}`]) || A.some(usedRole);

  return html`
    <div class="gl-rels">
      ${relRow('部件', 'built from', P, 'nothing decomposes it — it is a primitive here', partNote, drawn)}
      ${A.some(usedRole) ? appearsByRole(A, usedRole, usedNote)
        : relRow('出现于', 'appears in', A, 'nothing in the graph is built from it yet', usedNote)}
      ${vars.length ? relRow('异体', 'variant forms', vars, '') : ''}
      ${canon ? relRow('正体', 'the form it is a variant of', [canon.glyph], '') : ''}
      ${wordsRow(n)}
      ${notesRow(surface)}
      ${A.length ? html`<a class="gl-lens-link" data-lens="part:${surface}" href="#lens=part:${surface}">⊞ 以 ${surface} 为部件的 ${famOf(surface).length > 1 ? '' : A.length + ' 个'}字<span class="en"> · see them all in the grid</span> →</a>` : ''}
      ${soundFamilies()[surface] ? html`<a class="gl-lens-link" data-lens="sound:${surface}" href="#lens=sound:${surface}">声 读音像 ${surface} 的 ${soundFamilies()[surface].size} 个字<span class="en"> · its sound family</span> →</a>` : ''}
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

function chipFor(g, noteOf, faceOf) {
  const note = noteOf ? noteOf(g) : '';
  const fr = G.byGlyph[g] && G.byGlyph[g].frontier ? ' frontier' : '';
  const f = faceOf ? faceOf(g) : g;
  const to = G.byGlyph[f] ? f : g;            // 艹 has its own card; its 正体 row leads on to 艸
  const face = glyphFace(f);
  return note
    ? html`<button class="gl-chip gl-chip-noted${fr}" data-goto="g:${to}">${face}<span class="gl-chip-note">${note}</span></button>`
    : html`<button class="gl-chip${fr}" data-goto="g:${to}">${face}</button>`;
}

// An empty row only says so in English ("nothing decomposes it"); with English hidden
// the whole row goes, rather than leaving a bare label.
function relRow(zh, en, glyphs, emptyNote, noteOf, faceOf) {
  if (!glyphs.length && !emptyNote) { return ''; }
  const chip = g => chipFor(g, noteOf, faceOf);
  return html`
    <div class="gl-rel${glyphs.length ? '' : ' en'}">
      <div class="gl-rel-label"><span>${zh}</span><span class="en">${en}</span></div>
      <div class="gl-rel-body">
        ${glyphs.length
          ? glyphs.map(chip)
          : html`<span class="gl-none en">${emptyNote}</span>`}
      </div>
    </div>`;
}

// 词: the words written with this glyph, CN then JP, each opening its own dossier.
function wordsRow(n) {
  const ws = (G.vocabOf[n.id] || []).slice().sort((a, b) => (a.audience > b.audience) - (a.audience < b.audience));
  if (!ws.length) { return ''; }
  return html`
    <div class="gl-rel">
      <div class="gl-rel-label"><span>词</span><span class="en">words</span></div>
      <div class="gl-rel-body">${ws.map(w => html`
        <button class="gl-chip gl-chip-noted gl-word" data-goto="${w.id}" lang="${w.audience === 'jp' ? 'ja' : 'zh-CN'}">${w.glyph}<span class="gl-chip-note">${w.reading || ''}</span></button>`)}
      </div>
    </div>`;
}

// 注: each language's authored note on the glyph (common words, origin, the other script).
function notesRow(surface) {
  const note = lang => (G.bindById[`b:${surface}@${lang}`] || {}).extra || '';
  const cn = note('cn'), jp = note('jp');
  if (!cn && !jp) { return ''; }
  return html`
    <div class="gl-rel">
      <div class="gl-rel-label"><span>注</span><span class="en">notes</span></div>
      <div class="gl-rel-body gl-notes">
        ${cn ? html`<p lang="zh-CN"><span class="gl-form-l">中</span> ${cn}</p>` : ''}
        ${jp ? html`<p lang="ja"><span class="gl-form-l">日</span> ${jp}</p>` : ''}
      </div>
    </div>`;
}

// 数据: the probe's view (tier, id, what exists), collapsed: an authoring probe wants to
// see the GAPS (no stroke data, no audio) as plainly as the hits; a learner doesn't.
function probeData(n, r, isWord) {
  const tier = isWord ? 'word · 词' : (n.frontier ? 'frontier · 前沿' : `${n.tier} · ${({ stroke: '笔画', component: '部件', char: '字' })[n.tier] || ''}`);
  return html`
    <details class="gl-data">
      <summary>数据<span class="en"> · data</span></summary>
      <div class="gl-data-facts en">${r.id} · ${tier}</div>
      ${assets(n, r, isWord)}
    </details>`;
}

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
