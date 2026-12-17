// /srs/words.html?deck=chong: review a graph word deck (srs/decks/<name>.json, built by
// data/build-word-deck.py). Same log (shared/events.js) and scheduler (shared/srs-core.js)
// as the letter decks on /srs/; only the faces differ, one clear question each:
//   #read  the hanzi → say it and know it (back: the clip, pinyin, a photo)
//   #see   a photo → the word (back: hanzi, pinyin, the clip)
//   #hear  a sentence's clip and photo → understand it (back: the text)
// #see always shows the referent's lead photo; elsewhere the photo is picked at random from
// the set on every showing. The photo shown is logged with the review (look.photo).
// English stays behind a "?" button; a click logs a `gloss` event.
//
// Review load, never debt (board: review-load-not-debt):
// - rounds of ROUND cards; the header shows the round, never a due count; each round ends
//   on what was gained (words known, goals such as the page's riddles) and a choice;
// - the retention target is the learner's (a `setting` event, so replay stays exact);
// - new words wait when tomorrow already holds MAX_LOAD faces;
// - a face that keeps failing (LEECH stumbles) leaves the drill and points back to its card
//   on the topic page; meeting it there (the page logs `met`) brings it back;
// - words met on the page lately are introduced first.

(function () {
  const NEW_PER_DAY = 10;
  const ROUND = 15;
  const MAX_LOAD = 30;
  const LEECH = 3;
  const RETENTIONS = [0.8, 0.85, 0.9];
  const FSRS = window.FSRS;
  const S = window.LPSrs;
  const L = window.LPEvents;
  let f = null;
  let round = null; // {done, newItems: Set, knownAtStart: Set}
  const RATINGS = [FSRS.Rating.Again, FSRS.Rating.Hard, FSRS.Rating.Good, FSRS.Rating.Easy];
  const SYMBOLS = ['✗', '～', '✓', '✓✓'];
  const CLS = ['again', 'hard', 'good', 'easy'];
  const PROMPT = { read: '读?', see: '叫什么?', hear: '🔈 懂吗?' };
  const $ = (id) => document.getElementById(id);
  const pick = (xs) => xs[Math.floor(Math.random() * xs.length)];

  let deck = null;
  let current = null; // {face, item, kind, look, card, shownAt, revealedAt}
  let playing = null;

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

  function play(key) {
    if (!key) {
      return Promise.resolve(false);
    }
    if (playing) {
      playing.pause();
    }
    playing = new Audio(`../audio/${key}.mp3`);
    return playing.play().then(() => true, () => false);
  }

  function speaker(key) {
    const b = el('button', { type: 'button', class: 'speak', 'aria-label': 'play' }, '🔊');
    b.addEventListener('click', () => play(key));
    return b;
  }

  function photo(p) {
    if (!p) {
      return null;
    }
    return el('figure', null,
      el('img', { class: 'w-photo', alt: '', src: `../shared/referents/${p.file}` }),
      el('figcaption', { class: 'w-credit' },
        el('a', { href: p.source || null, target: '_blank', rel: 'noopener' }, `${p.credit} · ${p.license}`)));
  }

  // English, hidden until asked for; asking is logged.
  function glossButton(item, text) {
    const g = el('span', { class: 'w-gloss', hidden: '' }, text);
    const b = el('button', { type: 'button', class: 'w-q', title: 'English' }, '?');
    b.addEventListener('click', () => {
      g.hidden = false;
      b.hidden = true;
      L.append('gloss', { set: deck.set, word: item.id });
    });
    return [b, g];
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

  function retention() {
    const s = L.all((e) => e.kind === 'setting' && e.set === deck.set && e.key === 'retention').pop();
    return s && RETENTIONS.includes(s.value) ? s.value : 0.85;
  }

  // Words met on the topic page, most recent first (planDay's cfg.priority).
  function metOrder() {
    const seen = new Set();
    return L.all((e) => e.kind === 'met' && e.set === deck.set).reverse()
      .map((e) => e.item).filter((id) => !seen.has(id) && seen.add(id));
  }

  function pageLink(item, label) {
    if (!deck.page) {
      return null;
    }
    const href = item.kind === 'word' ? `${deck.page}#w=${encodeURIComponent(item.text)}` : deck.page;
    return el('a', { class: 'w-page', href, target: '_blank', rel: 'noopener' }, label);
  }

  // The header: this round's progress and today's minutes. Never a count of what's due.
  function stats() {
    const t = S.todayTotals(L.all(), deck.set, Date.now());
    const pips = el('span', { class: 'w-pips', 'aria-label': `${round.done} / ${ROUND}` },
      ...Array.from({ length: ROUND }, (_, i) => el('i', { class: i < round.done ? 'on' : null })));
    const sel = el('select', { id: 'retention', title: 'how much you aim to remember: lower means fewer reviews' },
      ...RETENTIONS.map((r) => el('option', { value: r }, `${Math.round(r * 100)}%`)));
    sel.value = String(retention());
    sel.addEventListener('change', () => {
      L.append('setting', { set: deck.set, key: 'retention', value: Number(sel.value) });
      f = S.scheduler(FSRS, { retention: Number(sel.value) });
      render();
    });
    $('stats').replaceChildren(pips, ' ', el('b', null, round.done), ' / ', ROUND,
      ' · ⏱ ', el('b', null, Math.round(t.ms / 60000)), ' 分钟 · ',
      el('label', { class: 'w-ret' }, '记住 ', sel));
  }

  // End of a round (or of everything for now): what was gained, then a choice.
  function summary(plan, state) {
    const now = Date.now();
    const known = new Set(S.knownItems(FSRS, deck, state, plan.leeches));
    const words = deck.items.filter((it) => it.kind === 'word');
    const knownWords = words.filter((it) => known.has(it.id));
    const gained = knownWords.filter((it) => !round.knownAtStart.has(it.id));
    const chip = (it) => el('span', { class: 'w-chip' }, it.text);
    const body = [el('p', { class: 'w-done-head' }, plan.next ? '✓ 这一轮完成了' : '✓ 现在都做完了')];
    const learning = words.filter((it) => !known.has(it.id) && it.faces.some((face) => state[face])).length;
    body.push(el('p', null, '认识的词 ', el('b', null, knownWords.length), ` / ${words.length}`,
      gained.length ? el('span', { class: 'w-up' }, ` +${gained.length}`) : null,
      learning ? ` · 在学 ${learning}` : null));
    if (gained.length) {
      body.push(el('div', { class: 'w-chips' }, gained.map(chip)));
    }
    const met = deck.items.filter((it) => round.newItems.has(it.id) && it.kind === 'word');
    if (met.length) {
      body.push(el('p', { class: 'w-sub' }, '新认识: '), el('div', { class: 'w-chips' }, met.map(chip)));
    }
    for (const g of deck.goals || []) {
      const k = g.words.filter((id) => known.has(id)).length;
      body.push(el('p', null, el('a', { href: g.href, target: '_blank', rel: 'noopener' }, g.zh),
        ': 能猜 ', el('b', null, k), ` / ${g.total}`));
    }
    const leechItems = deck.items.filter((it) => it.faces.some((face) => plan.leeches.includes(face)));
    if (leechItems.length) {
      body.push(el('p', { class: 'w-sub' }, '这几个回页面再看看 ',
        el('small', null, '(they rest until you meet them on the page)')),
      el('div', { class: 'w-chips' }, leechItems.map((it) => pageLink(it, it.kind === 'word' ? it.text : '🔈 句子') || chip(it))));
    }
    if (plan.throttled && !plan.newLeft) {
      body.push(el('p', { class: 'w-sub' }, '新词明天再来 —— 复习已经够了'));
    }
    if (!plan.next) {
      const dues = Object.entries(state).filter(([face]) => !plan.leeches.includes(face))
        .map(([, s]) => s.card.due.getTime()).filter((t) => t > now);
      if (dues.length) {
        body.push(el('p', { class: 'w-sub' }, `⏱ ${fmtInterval(Math.min(...dues) - now)}`));
      }
    }
    $('card').replaceChildren(el('div', { class: 'srs-done' }, ...body));
    const acts = [];
    if (plan.next) {
      const again = el('button', { class: 'show', type: 'button' }, '再来一轮');
      again.addEventListener('click', () => {
        newRound(state);
        render();
      });
      acts.push(again);
    }
    if (deck.page) {
      acts.push(el('a', { class: 'btn-ctrl w-back', href: deck.page }, `回到${deck.title}页`));
    }
    $('actions').replaceChildren(...acts);
  }

  function newRound(state) {
    const st = state || S.fold(FSRS, f, L.all(), deck.set);
    round = { done: 0, newItems: new Set(), knownAtStart: new Set(S.knownItems(FSRS, deck, st)) };
  }

  function front(item, kind, look) {
    const head = el('div', { class: 'srs-kind' }, PROMPT[kind], look.isNew ? el('span', { class: 'new' }, '✨') : null);
    if (kind === 'read') {
      return [head, el('div', { class: 'w-text' }, item.text)];
    }
    if (kind === 'see') {
      return [head, photo(look.photo)];
    }
    const big = el('button', { type: 'button', class: 'srs-cue-play', 'aria-label': 'play' }, '🔊');
    big.addEventListener('click', () => play(item.audio));
    play(item.audio);
    return [head, photo(look.photo), big];
  }

  function back(item, kind, look) {
    if (item.kind === 'sentence') {
      return el('div', { class: 'srs-back' },
        el('div', { class: 'w-sent' }, item.text),
        el('div', { class: 'w-row' }, speaker(item.audio), ...glossButton(item, item.en)));
    }
    return el('div', { class: 'srs-back' },
      kind === 'see' ? el('div', { class: 'w-text' }, item.text) : null,
      el('div', { class: 'w-py' }, item.reading),
      el('div', { class: 'w-row' }, speaker(item.audio), ...glossButton(item, item.gloss), pageLink(item, '↗')),
      kind === 'read' ? photo(look.photo) : null);
  }

  function render() {
    const now = Date.now();
    const state = S.fold(FSRS, f, L.all(), deck.set);
    const plan = S.planDay(f, deck, state, L.marks(deck.set), now,
      { newPerDay: NEW_PER_DAY, maxLoad: MAX_LOAD, leech: LEECH, priority: metOrder() });
    stats();
    if (!plan.next || round.done >= ROUND) {
      current = null;
      summary(plan, state);
      return;
    }
    const item = deck.items.find((it) => it.faces.includes(plan.next));
    const kind = plan.next.split('#')[1];
    // A photo → word question needs the clearest picture, so #see always shows the lead
    // (a random keep can show a neighbour: a swarm for 蜜蜂 reads as 蜂群). Elsewhere the
    // photo is a reminder, not the question, so any of the set will do.
    const p = !item.photos.length ? null : kind === 'see' ? item.photos[0] : pick(item.photos);
    const look = { mode: 'words', photo: p, isNew: !state[plan.next] };
    current = {
      face: plan.next, item, kind, look, card: state[plan.next] ? state[plan.next].card : null, shownAt: now,
      newItem: !item.faces.some((face) => state[face]),
    };
    $('card').replaceChildren(...front(item, kind, look));
    const show = el('button', { class: 'show', type: 'button' }, '翻过来');
    show.addEventListener('click', reveal);
    $('actions').replaceChildren(show);
  }

  function reveal() {
    if (!current || current.revealedAt) {
      return;
    }
    const now = Date.now();
    current.revealedAt = now;
    const { item, kind, look } = current;
    $('card').append(back(item, kind, look));
    if (kind !== 'hear') {
      play(item.audio);
    }
    L.append('exposure', { set: deck.set, item: item.id });
    const card = current.card || FSRS.createEmptyCard(new Date(now));
    $('actions').replaceChildren(...RATINGS.map((r, i) => {
      const nextDue = f.next(card, new Date(now), r).card.due.getTime();
      const b = el('button', { class: CLS[i], type: 'button' },
        el('span', { class: 'key' }, i + 1),
        el('span', null, SYMBOLS[i]),
        el('small', null, fmtInterval(nextDue - now)));
      b.addEventListener('click', () => rate(r));
      return b;
    }));
  }

  function rate(r) {
    if (!current || !current.revealedAt) {
      return;
    }
    const now = Date.now();
    const { look } = current;
    L.append('review', {
      set: deck.set, face: current.face, rating: r,
      ms_answer: current.revealedAt - current.shownAt, ms_total: now - current.shownAt,
      look: { mode: look.mode, photo: look.photo ? look.photo.file : null },
    });
    round.done++;
    if (current.newItem) {
      round.newItems.add(current.item.id);
    }
    current = null;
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
      rate(RATINGS[Number(e.key) - 1]);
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
      alert(`Imported ${L.importJSON(await file.text())} new event(s).`);
      f = S.scheduler(FSRS, { retention: retention() });
      render();
    } catch (err) {
      alert('Import failed: ' + err.message);
    }
    e.target.value = '';
  });

  async function start() {
    const names = await fetch('decks/index.json').then((r) => (r.ok ? r.json() : [])).catch(() => []);
    if (!names.length) {
      $('card').textContent = 'No word decks built yet (python3 data/build-word-deck.py).';
      return;
    }
    const want = new URLSearchParams(location.search).get('deck');
    const name = names.includes(want) ? want : names[0];
    deck = await fetch(`decks/${name}.json`).then((r) => r.json());
    document.title = `复习 · ${deck.title}`;
    $('decks').replaceChildren(...names.map((d) =>
      el('a', { href: `?deck=${d}`, 'aria-current': d === name ? 'page' : null }, d === name ? deck.title : d)));
    f = S.scheduler(FSRS, { retention: retention() });
    newRound();
    if (!L.persistent) {
      $('warn').hidden = false;
      $('warn').textContent = 'This browser is not keeping storage for this page: reviews will be lost when it closes. Export the log before leaving.';
    }
    render();
  }

  start();
})();
