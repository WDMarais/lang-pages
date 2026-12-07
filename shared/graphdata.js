// Shared read layer over the data-layer graph (nodes · bindings · edges).
// Both /graph/ (ego view) and /glyph/ (single-endpoint dossier) load the graph
// through here, so the node→card projection lives in ONE place and the two pages
// can't drift. Plain globals, no modules — same convention as base.js/cards3.js.

const TAGMAP = { stroke: 'stroke', component: 'comp', char: 'char' };

// A part's job in one char (composes `role`, data/composition-roles.json), in display
// order. `live` marks the only role whose part may show its PICTURE beside the char:
// 火 really is the fire in 烟, but 頁 "head" no longer explains 预 "in advance" (orig),
// 青 only gives 清 its sound, and the 灬 in 馬 is legs, not fire (form).
const ROLES = {
  'semantic':      { mark: '义', zh: '表义',   en: 'gives the meaning', cls: 'semantic', live: true },
  'semantic:orig': { mark: '古', zh: '原义',   en: 'gave the meaning of an older sense', cls: 'orig' },
  'phonetic':      { mark: '声', zh: '表音',   en: 'gives the sound', cls: 'phonetic' },
  'form':          { mark: '形', zh: '记号',   en: 'shape only', cls: 'form' },
};

// loadGraph() → Promise<G>. G is the whole read model a page needs:
//   byGlyph     glyph        → node            (real + frontier)
//   byId        node id      → node            (glyphs, words, referents, entities)
//   bindById    binding id   → binding
//   refLabel    r:… id       → label
//   denotesOf   glyph        → r:… id
//   parts       glyph        → [glyphs it is built from]
//   appears     glyph        → [glyphs it appears in]
//   roleOf      'part>char'  → a ROLES key (composition-roles.json; absent = not typed yet)
//   drawnAs     'part>char'  → the folded form the char is written with (艸>节 → 艹)
//   vocabOf     node id      → [word nodes the glyph composes into]  (語彙, JP view)
//   refOf       node id      → referent node the glyph denotes       (the meaning)
//   clusters    cf:…/cg: id  → cluster record (authored association; n-ary payload)
//   confusOf    node id      → [clusters] the node is in, type=confusable (look-alikes)
//   cognateOf   node id      → [clusters] the node is in, type=cognate (shared origin)
//   sentOf      node id      → [sentence nodes] that use the word, glyph or construction (`uses` edges)
//   cxOf        node id      → [construction nodes] built on the word or glyph (把 → 把〈东西〉〈动作〉到〈地方〉)
// `base` is the site root as seen from the page: '..' for a page one dir deep (the
// default), '' (absolute /data/…) for pages deeper than that, e.g. the class lessons.
function loadGraph(base = '..') {
  return Promise.all([
    fetch(`${base}/data/nodes.json`).then(r => r.json()),
    fetch(`${base}/data/edges.json`).then(r => r.json()),
    fetch(`${base}/data/bindings.json`).then(r => r.json()),
  ]).then(([nd, ed, bd]) => {
    const G = {
      nodes: nd.nodes, byGlyph: {}, byId: {}, bindById: {}, refLabel: {},
      denotesOf: {}, parts: {}, appears: {}, vocabOf: {}, refOf: {},
      clusters: {}, confusOf: {}, cognateOf: {}, refImg: {}, roleOf: {}, drawnAs: {}, sentOf: {}, cxOf: {},
    };
    bd.bindings.forEach(b => (G.bindById[b.id] = b));
    nd.nodes.forEach(n => {
      G.byId[n.id] = n;
      if (n.kind === 'glyph') { G.byGlyph[n.glyph] = n; }
      else if (n.kind === 'referent') {
        G.refLabel[n.id] = n.label;
        // referent's own curated picture (data/referents.json → node.images), the
        // 义 bay's concrete anchor. First entry wins; pages are one dir deep.
        if (n.images && n.images.length) { G.refImg[n.id] = `${base}/shared/referents/${n.images[0].file}`; }
      }
    });
    ed.edges.forEach(e => {
      if (e.kind === 'composes') {
        // composes spans two tiers: glyph → glyph is sub-character structure (女 → 好);
        // glyph → word is vocabulary membership (人 → 人工). A glyph ego graph keys on
        // glyphs, so word targets feed vocabOf (the JP 語彙 list) rather than parts/appears.
        const toNode = G.byId[e.to];
        if (toNode && toNode.kind === 'word') {
          (G.vocabOf[e.from] = G.vocabOf[e.from] || []).push(toNode);
          return;
        }
        if (!e.from.startsWith('g:') || !e.to.startsWith('g:')) { return; }
        const f = e.from.slice(2), t = e.to.slice(2);
        (G.appears[f] = G.appears[f] || []).push(t);
        (G.parts[t] = G.parts[t] || []).push(f);
        if (e.role) { G.roleOf[`${f}>${t}`] = e.role; }
        if (e.as) { G.drawnAs[`${f}>${t}`] = e.as; }
      } else if (e.kind === 'uses') {
        // a construction's own parts (x:… → 把) feed cxOf; a sentence → anything feeds
        // sentOf, so sentOf['x:…'] is the sentences that use a construction
        const from = G.byId[e.from];
        if (!from) { return; }
        const idx = from.kind === 'construction' ? G.cxOf : G.sentOf;
        (idx[e.to] = idx[e.to] || []).push(from);
      } else if (e.kind === 'denotes' && e.from.startsWith('g:')) {
        // keep the FIRST denotes edge — that is sense 0 (the readings-block referent).
        // A polysemous glyph emits one edge per sense (生 → r:life, then r:raw); the 义
        // bay resolves the extra senses by their own denotes slug, so this handle must
        // stay pinned to sense 0 rather than being overwritten by the last sense.
        if (!(e.from.slice(2) in G.denotesOf)) { G.denotesOf[e.from.slice(2)] = e.to; }
        const fromNode = G.byId[e.from];
        if (fromNode && fromNode.kind === 'glyph' && G.byId[e.to]) { G.refOf[e.from] = G.byId[e.to]; }
      }
    });
    // authored clusters: the n-ary payload lives once in edges.json's `clusters`
    // sibling key; index by member so a node can ask "what am I confused with / kin to?"
    // without walking the clique. Split by association `type`: confusable feeds the
    // (warning) look-alike panel, cognate the (enrichment) shared-origin one — a cognate
    // must NOT surface as a confusable. Anything not cognate → confusOf (back-compat with
    // pre-`type` data). Absent key (older data) → simply no clusters.
    (ed.clusters || []).forEach(c => {
      G.clusters[c.id] = c;
      const idx = c.type === 'cognate' ? G.cognateOf : G.confusOf;
      (c.members || []).forEach(m => (idx[m] = idx[m] || []).push(c));
    });
    return G;
  });
}

// ── node → cards3 card (the projection /graph/ and /glyph/ both render) ──
// A sentence node as HTML, marking where it uses one of `hits`: {node id: true (mark the
// whole token) | 'x' (mark only that character in it)}. Marking follows the sentence's
// links, not its text, so 吸烟区 is not marked inside 非吸烟区. `ruby` shows pinyin.
function gdSentHtml(s, hits, { ruby = false } = {}) {
  const mk = x => `<mark class="sent-hit">${esc(x)}</mark>`;
  const word = t => {
    const h = t.id && hits[t.id];
    if (h === true) { return mk(t.t); }
    return [...t.t].map((ch, i) => {
      const c = (t.cards || [])[i];
      return (h && ch === h) || (c && hits[c]) ? mk(ch) : esc(ch);
    }).join('');
  };
  return raw((s.seg || [{ t: s.text }]).map(t =>
    ruby && t.py ? `<ruby>${word(t)}<rt>${esc(t.py)}</rt></ruby>` : word(t)).join(''));
}

function gdView(b) {
  const v = { name: b.name, reading: b.readings[0] || '', gloss: b.gloss, extra: b.extra };
  if (b.appearsIn) { v.appearsIn = { char: b.appearsIn.glyph, reading: b.appearsIn.reading, gloss: b.appearsIn.gloss }; }
  return v;
}
function cardFromNode(G, node) {
  const cn = G.bindById[`b:${node.glyph}@cn`], jp = G.bindById[`b:${node.glyph}@jp`];
  return {
    glyph: node.glyph, tag: TAGMAP[node.tier],
    image: node.media.image, animated: node.media.animated,
    // content-keyed bank keys stamped on the node by build-graph (cnSrc/jpSrc)
    cnAudioKey: node.cnAudioKey, cnExAudioKey: node.cnExAudioKey,
    jpAudioKey: node.jpAudioKey, jpExAudioKey: node.jpExAudioKey,
    cn: gdView(cn), jp: gdView(jp),
  };
}

// facts(): the one-line reading summary the ego card and the dossier hero share.
function gdFacts(G, glyph) {
  const cn = G.bindById[`b:${glyph}@cn`], jp = G.bindById[`b:${glyph}@jp`];
  const py = (cn && cn.readings[0]) || '';
  const kana = (jp && jp.readings[0]) || '';
  // a Kangxi radical's original sense when it isn't the primary (頁 head, now "page")
  const orig = ((G.byGlyph[glyph] || {}).senses || []).find(s => s.original);
  return {
    py, kana,
    gloss: (cn && cn.gloss) || (jp && jp.gloss) || '',
    origGloss: orig ? orig.gloss : '',
  };
}
