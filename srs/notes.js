// /srs/notes.html: the ✎ card notes (card-note events, shared/events.js), grouped by
// face, each card with its review history; a note is closed by a card-note-done event.
// Below them, leeches with no open note: faces that keep failing (stumbles, srs-core fold)
// and may want a redesign nobody has written down yet. "Copy" gives the open notes as
// Markdown for an agent session that proposes card changes (board: srs-card-notes).

(function () {
  const FSRS = window.FSRS;
  const S = window.LPSrs;
  const P = window.LPPlan;
  const L = window.LPEvents;
  const LETTERS = ['ru', 'ar'];
  const SYM = { 1: '✗', 2: '～', 3: '✓', 4: '✓✓' };
  const $ = (id) => document.getElementById(id);

  function el(tag, attrs, ...kids) {
    const n = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v === null || v === undefined) {
        continue;
      }
      if (k === 'class') {
        n.className = v;
      } else {
        n.setAttribute(k, v);
      }
    }
    for (const k of kids.flat()) {
      if (k !== null && k !== undefined && k !== false) {
        n.append(k instanceof Node ? k : document.createTextNode(String(k)));
      }
    }
    return n;
  }

  const getJSON = (url) => fetch(url).then((r) => (r.ok ? r.json() : null)).catch(() => null);
  const fmt = (t) => new Date(t).toLocaleString([], { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
  const plural = (k, word) => `${k} ${word}${k === 1 ? '' : 's'}`;
  const day = (t) => new Date(t).toISOString().slice(0, 10);

  // face → {label, deck (name for the link), href}: from every deck we can load
  let faces = {};
  async function loadDecks() {
    const out = {};
    const names = (await getJSON('decks/index.json')) || [];
    const words = await Promise.all(names.map((n) => getJSON(`decks/${n}.json`).then((d) => [n, d])));
    for (const [name, d] of words) {
      for (const it of (d && d.items) || []) {
        for (const face of it.faces) {
          if (!out[face]) {
            const text = it.text.length > 24 ? `${it.text.slice(0, 23)}…` : it.text;
            out[face] = { label: `${text} · ${face.split('#')[1]}`, deck: name, href: `words.html?deck=${name}` };
          }
        }
      }
    }
    for (const lang of LETTERS) {
      const d = await getJSON(`../atoms/${lang}/deck.json`);
      for (const it of (d && d.items) || []) {
        for (const face of it.faces) {
          out[face] = { label: `${it.glyph} · ${face.split('#')[1]}`, deck: lang, href: `letters.html?deck=${lang}` };
        }
      }
    }
    faces = out;
  }

  // per face: {reviews, lapses, stumbles, last, ratings: [last 10]}
  function history() {
    const events = L.all();
    const f = S.scheduler(FSRS, { retention: 0.9 });
    const state = S.fold(FSRS, f, events);
    const ratings = {};
    for (const e of events) {
      if (e.kind === 'review') {
        (ratings[e.face] = ratings[e.face] || []).push(e.rating);
      }
    }
    for (const [face, s] of Object.entries(state)) {
      s.ratings = (ratings[face] || []).slice(-10);
    }
    return state;
  }

  function histLine(s) {
    if (!s) {
      return el('p', { class: 'nt-hist' }, 'not reviewed yet');
    }
    return el('p', { class: 'nt-hist' },
      `${plural(s.reviews, 'review')} · ${plural(s.lapses, 'lapse')} · `,
      s.stumbles ? `${s.stumbles} stumbles since last met · ` : null,
      'last: ', el('span', { class: 'r' }, s.ratings.map((r) => SYM[r]).join(' ')),
      ` (${fmt(s.last)})`);
  }

  // Open notes grouped by face, the face with the latest note first.
  function groups(notes) {
    const by = new Map();
    for (const n of notes) {
      if (!by.has(n.face)) {
        by.set(n.face, []);
      }
      by.get(n.face).push(n);
    }
    return [...by.entries()].sort((a, b) => b[1].at(-1).t - a[1].at(-1).t);
  }

  const labelOf = (face, notes) => (notes && notes.length ? notes.at(-1).label : null) || (faces[face] && faces[face].label) || face;

  function done(ids) {
    for (const id of ids) {
      L.append('card-note-done', { note: id });
    }
    render();
  }

  function cardBox(face, notes, hist, cls) {
    const info = faces[face];
    const head = el('div', { class: 'nt-head' },
      el('span', { class: 'nt-label', lang: 'zh-CN' }, labelOf(face, notes)),
      el('span', { class: 'nt-face' }, face),
      info ? el('a', { href: info.href, class: 'nt-face' }, `deck ${info.deck} ↗`) : null);
    const box = el('div', { class: `nt-card${cls ? ` ${cls}` : ''}` }, head, histLine(hist[face]));
    if (notes && notes.length) {
      box.append(el('ul', { class: 'nt-list' }, notes.map((n) => {
        const li = el('li', null, el('span', { class: 'when' }, fmt(n.t)), el('span', { class: 'text' }, n.text));
        if (!n.done) {
          const b = el('button', { type: 'button', class: 'nt-done', title: 'Dealt with' }, '✓ done');
          b.addEventListener('click', () => done([n.id]));
          li.append(b);
        }
        return li;
      })));
    }
    return box;
  }

  function markdown(open, hist) {
    const lines = [
      '# lang-pages card notes (open)',
      '',
      `Exported ${new Date().toISOString().slice(0, 16).replace('T', ' ')}. Typed mid-review; each card's review history beside it`,
      '(ratings: ✗ again, ～ hard, ✓ good, ✓✓ easy). Word decks are authored in data/decks/<deck>.json,',
      'sentences in data/sentences.json. Propose a change per card; mark notes done on /srs/notes.html.',
      '',
    ];
    for (const [face, notes] of open) {
      const info = faces[face];
      const s = hist[face];
      lines.push(`## ${labelOf(face, notes)}`, '');
      lines.push(`- face: \`${face}\`${info ? ` · deck: ${info.deck}` : ''} · set: ${notes[0].set}`);
      lines.push(s ? `- history: ${plural(s.reviews, 'review')}, ${plural(s.lapses, 'lapse')}, ${plural(s.stumbles, 'stumble')} since last met; last ratings ${s.ratings.map((r) => SYM[r]).join(' ')} (${day(s.last)})`
        : '- history: not reviewed yet');
      for (const n of notes) {
        lines.push(`- note ${day(n.t)}: ${n.text}`);
      }
      lines.push('');
    }
    return lines.join('\n');
  }

  let lastMd = '';
  function render() {
    const all = L.notes();
    const hist = history();
    const open = groups(all.filter((n) => !n.done));
    const shut = groups(all.filter((n) => n.done));
    const noted = new Set(open.map(([face]) => face));
    $('stats').textContent = `${all.filter((n) => !n.done).length} open · ${open.length} cards`;
    lastMd = markdown(open, hist);

    $('open').replaceChildren(...(open.length
      ? open.map(([face, notes]) => cardBox(face, notes, hist))
      : [el('p', { class: 'hub-sub' }, 'No open notes. While reviewing, press n (or ✎) to note a card.')]));

    const leeches = Object.entries(hist)
      .filter(([face, s]) => !noted.has(face) && (s.stumbles >= P.WORDS.leech || s.lapses >= 2))
      .sort((a, b) => b[1].lapses + b[1].stumbles - (a[1].lapses + a[1].stumbles));
    $('leeches').replaceChildren(...(leeches.length ? [
      el('h2', null, 'Slipping, no note yet ', el('small', { class: 'nt-face' }, `(≥${P.WORDS.leech} stumbles or ≥2 lapses)`)),
      ...leeches.map(([face]) => cardBox(face, [], hist, 'leech')),
    ] : []));

    $('old').replaceChildren(...(shut.length ? [el('details', { class: 'nt-old' },
      el('summary', null, `Done (${shut.reduce((k, [, ns]) => k + ns.length, 0)})`),
      ...shut.map(([face, notes]) => cardBox(face, notes, hist)))] : []));
  }

  $('copyBtn').addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(lastMd);
      $('copyBtn').textContent = '✓ Copied';
    } catch {
      $('copyBtn').textContent = 'Copy failed: use Download';
    }
    setTimeout(() => ($('copyBtn').textContent = '📋 Copy open notes (Markdown)'), 2000);
  });
  $('mdBtn').addEventListener('click', () => {
    const a = el('a', { download: `card-notes-${day(Date.now())}.md`,
      href: URL.createObjectURL(new Blob([lastMd], { type: 'text/markdown' })) });
    a.click();
    URL.revokeObjectURL(a.href);
  });

  window.LPChrome.init({ onImport: render });
  loadDecks().then(render);
})();
