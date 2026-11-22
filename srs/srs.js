// /srs/ review page: one deck at a time (?deck=ru). The log (shared/events.js) is the
// only state; every render replays it (shared/srs-core.js) and asks for the next face.
//
// A face is shown front first; Space (or Show) reveals the back with the letter's
// name, sound and anchor words, and logs the anchors as exposure. Rating 1–4 logs a
// review with two timings: ms_answer (shown → revealed, the thinking time) and
// ms_total (shown → rated, the review cost the spec's primary metric sums).
//
// Anchors are display only: they never become scored items (docs/graph-order-test.md H).

(function () {
  const DECKS = ['ru', 'ar']; // atoms/<lang>/deck.json; a missing deck is skipped
  const NEW_PER_DAY = 10;
  const FSRS = window.FSRS;
  const S = window.LPSrs;
  const L = window.LPEvents;
  const f = S.scheduler(FSRS);
  const RATINGS = [
    { r: FSRS.Rating.Again, label: 'Again', cls: 'again' },
    { r: FSRS.Rating.Hard, label: 'Hard', cls: 'hard' },
    { r: FSRS.Rating.Good, label: 'Good', cls: 'good' },
    { r: FSRS.Rating.Easy, label: 'Easy', cls: 'easy' },
  ];

  const $ = (id) => document.getElementById(id);
  let deck = null;
  let lang = null;
  let current = null; // {face, item, shownAt, revealedAt}
  let timer = null;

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

  function fmtInterval(ms) {
    const m = ms / 60000;
    if (m < 60) {
      return Math.max(1, Math.round(m)) + ' min';
    }
    if (m < 60 * 24) {
      return Math.round(m / 60) + ' h';
    }
    const d = m / (60 * 24);
    return d < 30 ? Math.round(d) + ' d' : (d / 30).toFixed(1) + ' mo';
  }

  // The anchor word with every occurrence of the item's letter marked.
  function marked(word, item) {
    const letters = new Set([item.glyph, item.lower, ...(item.matches || [])].filter(Boolean));
    const out = [];
    for (const ch of word) {
      out.push(letters.has(ch) ? el('mark', null, ch) : ch);
    }
    return out;
  }

  function anchorsList(item) {
    return el('ul', { class: 'srs-anchors' }, item.anchors.map((a) =>
      el('li', { title: a.note || null },
        el('span', { class: 'pic', 'aria-hidden': 'true' }, a.pic),
        el('span', { lang, dir: deck.profile.dir }, marked(a.word, item)),
        el('span', { class: 'tr' }, a.translit))));
  }

  function glyphBlock(item) {
    const g = el('div', { class: 'srs-glyph', lang, dir: deck.profile.dir }, item.glyph);
    if (item.lower && item.lower !== item.glyph) {
      g.append(el('span', { class: 'lower' }, item.lower));
    }
    const blocks = [g];
    if (item.forms) {
      blocks.push(el('div', { class: 'srs-forms', lang, dir: 'rtl' },
        ['isolated', 'initial', 'medial', 'final'].filter((k) => item.forms[k]).map((k) =>
          el('span', null, item.forms[k], el('small', { dir: 'ltr' }, k)))));
    }
    return blocks;
  }

  function cueBlock(item) {
    // Until the audio bank exists, the sound cue is the letter's name, romanisation and IPA.
    return el('div', { class: 'srs-cue' }, item.translit, el('span', { class: 'ipa' }, `/${item.ipa}/`));
  }

  function backBlock(item) {
    return el('div', { class: 'srs-back' },
      el('div', { class: 'srs-name' },
        el('span', { lang }, item.name),
        el('span', { class: 'tr' }, item.translit),
        el('span', { class: 'ipa' }, `/${item.ipa}/`)),
      item.note ? el('p', { class: 'srs-note' }, item.note) : null,
      anchorsList(item));
  }

  function stats(plan, state) {
    const t = S.todayTotals(L.all(), deck.set, Date.now());
    $('stats').replaceChildren(
      el('b', null, plan.due.length), ' due · ',
      el('b', null, plan.newLeft), ' new left today · ',
      el('b', null, t.reviews), ' reviews, ',
      el('b', null, Math.round(t.ms / 60000)), ' min today · ',
      deck.items.filter((it) => it.faces.some((face) => state[face])).length,
      ' of ', deck.items.length, ' letters started');
  }

  function render() {
    clearTimeout(timer);
    const now = Date.now();
    const state = S.fold(FSRS, f, L.all(), deck.set);
    const plan = S.planDay(f, deck, state, L.marks(deck.set), now, { newPerDay: NEW_PER_DAY });
    stats(plan, state);

    if (!plan.next) {
      current = null;
      const dues = Object.values(state).map((s) => s.card.due.getTime()).filter((t) => t > now);
      const soonest = dues.length ? Math.min(...dues) : null;
      $('card').replaceChildren(el('div', { class: 'srs-done' },
        el('p', null, 'Done for now.'),
        el('p', null, soonest ? `Next review in ${fmtInterval(soonest - now)}.` : 'Nothing scheduled.')));
      $('actions').replaceChildren();
      if (soonest && soonest - now < 6 * 3600 * 1000) {
        timer = setTimeout(render, soonest - now + 500);
      }
      return;
    }

    const item = deck.items.find((it) => it.faces.includes(plan.next));
    const kind = plan.next.split('#')[1];
    current = { face: plan.next, item, kind, card: state[plan.next] ? state[plan.next].card : null, shownAt: now };
    const isNew = !state[plan.next];
    $('card').replaceChildren(
      el('div', { class: 'srs-kind' }, (isNew ? 'new · ' : '') + (kind === 'recognise' ? 'read it' : 'write it')),
      ...(kind === 'recognise' ? glyphBlock(item) : [cueBlock(item)]));
    $('actions').replaceChildren(el('button', { class: 'show', type: 'button', id: 'showBtn' }, 'Show'));
    $('showBtn').addEventListener('click', reveal);
  }

  function reveal() {
    if (!current || current.revealedAt) {
      return;
    }
    const now = Date.now();
    current.revealedAt = now;
    const { item, kind } = current;
    if (kind === 'recall') {
      $('card').append(...glyphBlock(item));
    }
    $('card').append(backBlock(item));
    L.append('exposure', { set: deck.set, item: item.id, anchors: item.anchors.map((a) => a.word) });

    const card = current.card || FSRS.createEmptyCard(new Date(now));
    $('actions').replaceChildren(...RATINGS.map(({ r, label, cls }) => {
      const nextDue = f.next(card, new Date(now), r).card.due.getTime();
      const b = el('button', { class: cls, type: 'button' }, label, el('small', null, fmtInterval(nextDue - now)));
      b.addEventListener('click', () => rate(r));
      return b;
    }));
  }

  function rate(r) {
    if (!current || !current.revealedAt) {
      return;
    }
    const now = Date.now();
    L.append('review', {
      set: deck.set, face: current.face, rating: r,
      ms_answer: current.revealedAt - current.shownAt, ms_total: now - current.shownAt,
    });
    render();
  }

  document.addEventListener('keydown', (e) => {
    if (e.target.closest && e.target.closest('input, textarea')) {
      return;
    }
    if (e.key === ' ' || e.key === 'Enter') {
      e.preventDefault();
      reveal();
    } else if (['1', '2', '3', '4'].includes(e.key)) {
      rate(Number(e.key));
    }
  });

  $('exportBtn').addEventListener('click', () => {
    const blob = new Blob([L.exportJSON()], { type: 'application/json' });
    const a = el('a', { href: URL.createObjectURL(blob), download: `lang-pages-events-${new Date().toISOString().slice(0, 10)}.json` });
    a.click();
    URL.revokeObjectURL(a.href);
  });
  $('importFile').addEventListener('change', async (e) => {
    const file = e.target.files[0];
    if (!file) {
      return;
    }
    try {
      const added = L.importJSON(await file.text());
      alert(`Imported ${added} new event(s).`);
      render();
    } catch (err) {
      alert('Import failed: ' + err.message);
    }
    e.target.value = '';
  });

  async function start() {
    const want = new URLSearchParams(location.search).get('deck') || DECKS[0];
    const found = [];
    for (const d of DECKS) {
      try {
        const res = await fetch(`../atoms/${d}/deck.json`);
        if (res.ok) {
          found.push([d, await res.json()]);
        }
      } catch {
        /* deck not built: skip */
      }
    }
    if (!found.length) {
      $('card').textContent = 'No decks built yet (python3 data/build-atoms.py).';
      return;
    }
    const pick = found.find(([d]) => d === want) || found[0];
    [lang, deck] = pick;
    document.documentElement.lang = lang;
    document.title = `Review · ${deck.profile.endonym}`;
    $('decks').replaceChildren(...found.map(([d, dk]) =>
      el('a', { href: `?deck=${d}`, 'aria-current': d === lang ? 'page' : null, lang: d }, dk.profile.endonym)));
    if (!L.persistent) {
      $('warn').hidden = false;
      $('warn').textContent = 'This browser is not keeping storage for this page: reviews will be lost when it closes. Export the log before leaving.';
    }
    render();
  }

  start();
})();
