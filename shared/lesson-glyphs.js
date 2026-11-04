// The 字 panel for a lesson page: the lesson's new glyphs, read from the graph.
//   看义符 — the glyphs grouped by their meaning part (composes role 'semantic'), each
//            group under that part's own picture: 汤 清 share 氵, so both are about water.
//   听声符 — each sound part next to the glyph it voices, graded by how well the sound
//            still matches (青 qīng → 清 qīng holds; 卑 bēi → 牌 pái has drifted), so a
//            learner knows which hints to trust.
// Every glyph links to its /glyph/ dossier. Needs base.js (html) and graphdata.js.
//
//   renderLessonGlyphs('glyph-panel', ['预', '定', …]);

function renderLessonGlyphs(hostId, glyphs) {
  const host = document.getElementById(hostId);
  if (!host) { return; }
  loadGraph('').then(G => { host.innerHTML = lgPanel(G, glyphs); lgBind(host); })
    .catch(() => { host.innerHTML = '<p class="lg-none">graph unavailable</p>'; });
}

// ── sound match ──────────────────────────────────────────────────────────────
// Compare two pinyin syllables: same with tone / same but tone / sharing the
// initial or the final / neither.
const LG_INITIALS = ['zh', 'ch', 'sh', 'b', 'p', 'm', 'f', 'd', 't', 'n', 'l', 'g', 'k', 'h',
  'j', 'q', 'x', 'r', 'z', 'c', 's', 'y', 'w'];
const LG_GRADES = {
  same:    { zh: '同音',     en: 'same sound',       rank: 0 },
  tone:    { zh: '只差声调', en: 'only the tone differs', rank: 1 },
  near:    { zh: '音近',     en: 'close',            rank: 2 },
  drifted: { zh: '音变了',   en: 'has drifted',      rank: 3 },
};
function lgPlain(py) { return py.normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/ü/g, 'v').toLowerCase(); }
function lgSplit(s) {
  const i = LG_INITIALS.find(x => s.startsWith(x)) || '';
  return [i, s.slice(i.length)];
}
function lgGrade(partPy, charPy) {
  if (!partPy || !charPy) { return null; }
  if (partPy === charPy) { return 'same'; }
  const a = lgPlain(partPy), b = lgPlain(charPy);
  if (a === b) { return 'tone'; }
  const [ai, af] = lgSplit(a), [bi, bf] = lgSplit(b);
  return (ai && ai === bi) || af === bf ? 'near' : 'drifted';
}

// ── panel ────────────────────────────────────────────────────────────────────
function lgPanel(G, glyphs) {
  const real = glyphs.filter(g => G.byGlyph[g] && !G.byGlyph[g].frontier);
  const py = g => gdFacts(G, g).py;
  const role = (p, g) => G.roleOf[`${p}>${g}`];
  // the graph folds a part onto its canonical card (氵 → 水, 页 → 頁); show it as a CN
  // lesson writes it: the simplified form, else the side form. Links stay canonical.
  const shown = g => {
    const n = G.byGlyph[g] || {};
    return n.script?.simplified?.[0]?.glyph || (n.variants || [])[0] || g;
  };

  // 看义符: group by meaning part. A part whose meaning still fits (烟 ← 火) groups
  // under its picture; one that fitted only an older sense (荐 ← 艹, once a straw mat)
  // groups under 古 with no picture, so the panel never claims 荐 is about plants.
  // Glyphs with no typed meaning part go last.
  const groups = new Map(), rest = [];
  real.forEach(g => {
    const sem = (G.parts[g] || []).filter(p => /^semantic/.test(role(p, g) || ''));
    if (!sem.length) { rest.push(g); return; }
    sem.forEach(p => {
      const key = `${p}|${role(p, g)}`;
      if (!groups.has(key)) { groups.set(key, { p, live: !!ROLES[role(p, g)].live, gs: [] }); }
      groups.get(key).gs.push(g);
    });
  });
  const ordered = [...groups.values()].sort((a, b) => (b.live - a.live) || (b.gs.length - a.gs.length));

  // 听声符: every (sound part → glyph) pair, best-matching first
  const pairs = [];
  real.forEach(g => (G.parts[g] || []).forEach(p => {
    if (role(p, g) === 'phonetic') { pairs.push({ p, g, grade: lgGrade(py(p), py(g)) }); }
  }));
  pairs.sort((x, y) => (LG_GRADES[x.grade]?.rank ?? 9) - (LG_GRADES[y.grade]?.rank ?? 9));

  const chip = g => html`<a class="lg-glyph" href="/glyph/#${encodeURIComponent(g)}" title="${gdFacts(G, g).gloss}">
      <span class="lg-g">${shown(g)}</span><span class="lg-py">${py(g)}</span></a>`;
  const play = (...gs) => {
    const srcs = gs.map(g => G.byGlyph[g]?.cnAudioKey).filter(Boolean).map(k => `/audio/cn/${k}.mp3`);
    return srcs.length ? html`<button class="lg-play" data-srcs="${srcs.join(' ')}" aria-label="play">▶</button>` : '';
  };

  return html`
    <div class="lg-half">
      <h3 class="lg-h">看义符 <span class="en">· the meaning part</span></h3>
      <div class="lg-groups">
        ${ordered.map(({ p, live, gs }) => {
          const img = live && G.refImg[G.denotesOf[p]];
          return html`
            <div class="lg-group${live ? '' : ' lg-orig'}">
              <a class="lg-part" href="/glyph/#${encodeURIComponent(p)}">
                ${img ? html`<img src="${img}" alt="" loading="lazy">` : ''}
                <span class="lg-part-g">${shown(p)}</span>
                ${live ? '' : html`<span class="lg-part-gloss">古 · 原义<span class="en"> · fitted an older sense</span></span>`}
                <span class="lg-part-gloss en">${((!live && gdFacts(G, p).origGloss) || gdFacts(G, p).gloss).split(';')[0]}</span>
              </a>
              <div class="lg-members">${gs.map(chip)}</div>
            </div>`;
        })}
        ${rest.length ? html`
          <div class="lg-group lg-rest">
            <div class="lg-part"><span class="lg-part-g lg-q">？</span>
              <span class="lg-part-gloss">还没标<span class="en"> · parts not typed yet</span></span></div>
            <div class="lg-members">${rest.map(chip)}</div>
          </div>` : ''}
      </div>
    </div>
    <div class="lg-half">
      <h3 class="lg-h">听声符 <span class="en">· the sound part</span></h3>
      <div class="lg-pairs">
        ${pairs.map(({ p, g, grade }) => {
          const gr = LG_GRADES[grade] || { zh: '', en: '' };
          return html`
            <div class="lg-pair lg-${grade}">
              ${play(p, g)}
              ${chip(p)}<span class="lg-arrow">→</span>${chip(g)}
              <span class="lg-grade">${gr.zh}<span class="en"> · ${gr.en}</span></span>
            </div>`;
        })}
      </div>
    </div>`;
}

// ▶ plays the sound part, then the glyph it voices
function lgBind(host) {
  let run = 0;
  host.querySelectorAll('.lg-play').forEach(b => b.addEventListener('click', async () => {
    const me = ++run;
    for (const src of b.dataset.srcs.split(' ')) {
      if (me !== run) { return; }
      await new Promise(res => {
        const a = new Audio(src);
        a.addEventListener('ended', res); a.addEventListener('error', res);
        a.play().catch(res);
      });
      await new Promise(res => setTimeout(res, 350));
    }
  }));
}
