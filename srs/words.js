// /srs/words.html?deck=chong: review a graph word deck (srs/decks/<name>.json, built by
// data/build-word-deck.py). Same log (shared/events.js) and scheduler (shared/srs-core.js)
// as the letter decks on /srs/; only the faces differ, one clear question each
// (board: split-card-faces):
//   #read   the word → say it (back: the clip, pinyin, a photo, its context sentences)
//   #sense  the word → pick its photo out of four; checked, so a wrong pick allows only ✗
//   #see    a photo → the word (back: hanzi, pinyin, the clip)
//   #parts  a glyph → what it's made of (back: its parts, the ones you know marked)
//   #write  a glyph → write it in a HanziWriter quiz; checked, mistakes cap the rating
//   #hear   a sentence's clip and photo → understand it (back: the text)
// Sentences are context first: shown on the backs of their words' cards, and drilled only
// once every deck word in them is known. A glyph's cards wait until a word holding it was
// first reviewed on an earlier day, so the word is met before its glyphs.
// #see and #sense show the referent's lead photo; elsewhere the photo is picked at random
// from the set on every showing. The photo shown is logged with the review (look.photo).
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
  const PROMPT = { read: '读?', sense: '是哪个?', see: '叫什么?', parts: '由什么组成?', write: '写一写', hear: '🔈 懂吗?' };
  const $ = (id) => document.getElementById(id);
  const pick = (xs) => xs[Math.floor(Math.random() * xs.length)];
  const shuffle = (xs) => xs.map((x) => [Math.random(), x]).sort((a, b) => a[0] - b[0]).map((p) => p[1]);

  let deck = null;
  // {face, item, kind, look, card, shownAt, revealedAt, allowed: [rating index] | null}
  let current = null;
  let known = new Set(); // known item ids, as of the last render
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

  // Words met on the topic page, most recent first (planDay's cfg.priority); each word's
  // glyphs follow it.
  function metOrder() {
    const seen = new Set();
    return L.all((e) => e.kind === 'met' && e.set === deck.set).reverse()
      .map((e) => e.item)
      .flatMap((id) => (id.startsWith('w:') ? [id, ...[...id.slice(2)].map((g) => `g:${g}`)] : [id]))
      .filter((id) => !seen.has(id) && seen.add(id));
  }

  // What the drill may show today: the deck minus the items still being context.
  // - a sentence waits until every deck word in it is known;
  // - a glyph waits until a word holding it was first reviewed before today.
  function drillDeck(state, now) {
    const start = S.dayStart(now);
    const begun = (it) => it.faces.some((face) => state[face]);
    const metBefore = new Set(deck.items
      .filter((it) => it.kind === 'word'
        && Math.min(...it.faces.map((face) => (state[face] ? state[face].first : Infinity))) < start)
      .flatMap((it) => [...it.text]));
    // ...and its deck parts with it, since parts come first (蜜蜂 opens 蜜 and 蜂, and so 虫)
    const glyphs = new Map(deck.items.filter((it) => it.kind === 'glyph').map((it) => [it.text, it]));
    for (const g of metBefore) {
      ((glyphs.get(g) || {}).parts || []).forEach((p) => metBefore.add(p.g));
    }
    return {
      ...deck,
      items: deck.items.filter((it) => {
        if (it.kind === 'sentence') {
          return it.words.length > 0 && it.words.every((id) => known.has(id));
        }
        if (it.kind === 'glyph') {
          return begun(it) || metBefore.has(it.text);
        }
        return true;
      }),
    };
  }

  // Back to where the item lives: a word's card on the topic page, a glyph's dossier. The
  // page logs `met` for words; a glyph link logs it on the click.
  function pageLink(item, label) {
    if (item.kind === 'glyph') {
      const a = el('a', { class: 'w-page', href: `/glyph/#${encodeURIComponent(item.text)}`, target: '_blank', rel: 'noopener' }, label);
      a.addEventListener('click', () => L.append('met', { set: deck.set, item: item.id, src: 'link' }));
      return a;
    }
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
    const chip = (it) => el('span', { class: 'w-chip' }, it.text);
    const body = [el('p', { class: 'w-done-head' }, plan.next ? '✓ 这一轮完成了' : '✓ 现在都做完了')];
    const gainedAll = [];
    for (const [kind, label] of [['word', '认识的词'], ['glyph', '认识的字']]) {
      const all = deck.items.filter((it) => it.kind === kind);
      if (!all.length) {
        continue;
      }
      const k = all.filter((it) => known.has(it.id));
      const gained = k.filter((it) => !round.knownAtStart.has(it.id));
      gainedAll.push(...gained);
      const learning = all.filter((it) => !known.has(it.id) && it.faces.some((face) => state[face])).length;
      body.push(el('p', null, `${label} `, el('b', null, k.length), ` / ${all.length}`,
        gained.length ? el('span', { class: 'w-up' }, ` +${gained.length}`) : null,
        learning ? ` · 在学 ${learning}` : null));
    }
    if (gainedAll.length) {
      body.push(el('div', { class: 'w-chips' }, gainedAll.map(chip)));
    }
    const met = deck.items.filter((it) => round.newItems.has(it.id) && it.kind !== 'sentence');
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
      el('div', { class: 'w-chips' }, leechItems.map((it) => pageLink(it, it.kind === 'sentence' ? '🔈 句子' : it.text) || chip(it))));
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

  // #sense: four lead photos, the word's and three from words sharing none of its glyphs
  // or photos (so 蜜蜂 never sits beside 工蜂's bee). Picking checks the answer.
  function choices(item) {
    const files = new Set(item.photos.map((p) => p.file));
    const others = shuffle(deck.items.filter((it) => it.kind === 'word' && it.id !== item.id && it.photos.length
      && ![...it.text].some((g) => item.text.includes(g))
      && !it.photos.some((p) => files.has(p.file))));
    return shuffle([item, ...others.slice(0, 3)]);
  }

  function choose(i) {
    if (!current || current.kind !== 'sense' || current.allowed) {
      return;
    }
    const picked = current.look.choices[i];
    if (!picked) {
      return;
    }
    const right = picked.id === current.item.id;
    current.look.picked = picked.id;
    current.allowed = right ? [1, 2, 3] : [0];
    $('card').querySelectorAll('.w-pick').forEach((b, j) => {
      b.disabled = true;
      const it = current.look.choices[j];
      if (it.id === current.item.id) {
        b.classList.add('right');
      } else if (j === i) {
        b.classList.add('wrong');
      }
    });
    reveal();
  }

  // #write: a HanziWriter quiz over the outline; mistakes cap the rating.
  function quiz(item) {
    const box = el('div');
    const msg = el('p', { class: 'w-quiz-msg' }, '按笔顺写');
    const giveUp = el('button', { type: 'button', class: 'btn-ctrl' }, '不会 · 看一遍');
    const wrap = [el('div', { class: 'w-quiz' }, box), msg, el('div', { class: 'w-row' }, giveUp)];
    if (typeof HanziWriter === 'undefined') {
      msg.textContent = '(stroke data unavailable: rate yourself)';
      giveUp.hidden = true;
      return wrap;
    }
    const face = current.face;
    const sz = Math.min(280, window.innerWidth - 60);
    const navy = getComputedStyle(document.documentElement).getPropertyValue('--navy').trim() || '#1E2A4A';
    const w = HanziWriter.create(box, item.text, {
      width: sz, height: sz, padding: sz * 0.08, showCharacter: false, showOutline: true,
      strokeColor: navy, outlineColor: '#D8D2C4', drawingWidth: 26,
      charDataLoader: (c, done) => fetch(`/shared/hanzi-data/${c}.json`).then((r) => r.json()).then(done),
    });
    const finish = (mistakes) => {
      if (!current || current.face !== face || current.allowed) {
        return;
      }
      // null: gave up and watched it written
      current.look.mistakes = mistakes;
      current.allowed = mistakes === 0 ? [1, 2, 3] : mistakes !== null && mistakes <= 2 ? [0, 1] : [0];
      giveUp.hidden = true;
      msg.textContent = mistakes === 0 ? '✓ 笔顺对了' : mistakes === null ? '看一遍，下次再写' : `错了 ${mistakes} 次`;
      reveal();
    };
    w.quiz({ onComplete: (d) => finish(d.totalMistakes) });
    giveUp.addEventListener('click', () => {
      w.cancelQuiz();
      w.hideCharacter();
      w.animateCharacter();
      finish(null);
    });
    return wrap;
  }

  function front(item, kind, look) {
    const head = el('div', { class: 'srs-kind' }, PROMPT[kind], look.isNew ? el('span', { class: 'new' }, '✨') : null);
    if (kind === 'read' || kind === 'parts') {
      return [head, el('div', { class: 'w-text' }, item.text)];
    }
    if (kind === 'sense') {
      const picks = look.choices.map((it, i) => {
        const b = el('button', { type: 'button', class: 'w-pick', 'aria-label': `${i + 1}` },
          el('img', { alt: '', src: `../shared/referents/${it.photos[0].file}` }),
          el('span', { class: 'key' }, i + 1));
        b.addEventListener('click', () => choose(i));
        return b;
      });
      return [head, el('div', { class: 'w-text' }, item.text), el('div', { class: 'w-picks' }, picks)];
    }
    if (kind === 'write') {
      return [head, ...quiz(item)];
    }
    if (kind === 'see') {
      return [head, photo(look.photo)];
    }
    const big = el('button', { type: 'button', class: 'srs-cue-play', 'aria-label': 'play' }, '🔊');
    big.addEventListener('click', () => play(item.audio));
    play(item.audio);
    return [head, photo(look.photo), big];
  }

  // A word's context: the deck sentences holding it, read and heard, never rated here.
  function context(item) {
    const sents = deck.items.filter((it) => it.kind === 'sentence' && it.words.includes(item.id)).slice(0, 2);
    if (!sents.length) {
      return null;
    }
    return el('div', { class: 'w-ctx' }, sents.map((s) =>
      el('p', null, s.text, speaker(s.audio), ...glossButton(s, s.en))));
  }

  function back(item, kind, look) {
    if (item.kind === 'sentence') {
      return el('div', { class: 'srs-back' },
        el('div', { class: 'w-sent' }, item.text),
        el('div', { class: 'w-row' }, speaker(item.audio), ...glossButton(item, item.gloss || item.en)));
    }
    const row = el('div', { class: 'w-row' }, speaker(item.audio), ...glossButton(item, item.gloss), pageLink(item, '↗'));
    if (item.kind === 'glyph') {
      return el('div', { class: 'srs-back' },
        el('div', { class: 'w-py' }, item.reading), row,
        kind === 'parts' ? el('div', { class: 'w-parts' }, item.parts.map((p) =>
          el('a', { class: `w-part${known.has(`g:${p.g}`) ? ' known' : ''}`, href: `/glyph/#${encodeURIComponent(p.g)}`, target: '_blank', rel: 'noopener' },
            el('b', null, p.g), p.reading ? el('small', null, p.reading) : null))) : null,
        kind === 'parts' && item.note ? el('p', { class: 'w-note' }, item.note) : null);
    }
    return el('div', { class: 'srs-back' },
      kind === 'see' ? el('div', { class: 'w-text' }, item.text) : null,
      el('div', { class: 'w-py' }, item.reading), row,
      kind === 'read' ? photo(look.photo) : null,
      context(item));
  }

  function render() {
    const now = Date.now();
    const state = S.fold(FSRS, f, L.all(), deck.set);
    known = new Set(S.knownItems(FSRS, deck, state));
    const plan = S.planDay(f, drillDeck(state, now), state, L.marks(deck.set), now,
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
    const photos = item.photos || [];
    const p = !photos.length ? null : kind === 'see' || kind === 'sense' ? photos[0] : pick(photos);
    const look = { mode: 'words', photo: p, isNew: !state[plan.next] };
    if (kind === 'sense') {
      look.choices = choices(item);
    }
    current = {
      face: plan.next, item, kind, look, card: state[plan.next] ? state[plan.next].card : null, shownAt: now,
      newItem: !item.faces.some((face) => state[face]), allowed: null,
    };
    $('card').replaceChildren(...front(item, kind, look));
    if (checked(kind)) {
      $('actions').replaceChildren();
      return;
    }
    const show = el('button', { class: 'show', type: 'button' }, '翻过来');
    show.addEventListener('click', reveal);
    $('actions').replaceChildren(show);
  }

  // Faces the page checks itself: they reveal on the answer, not on 翻过来.
  const checked = (kind) => kind === 'sense' || (kind === 'write' && typeof HanziWriter !== 'undefined');

  function reveal() {
    if (!current || current.revealedAt || (checked(current.kind) && !current.allowed)) {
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
    const allowed = current.allowed || [0, 1, 2, 3];
    $('actions').replaceChildren(...RATINGS.map((r, i) => [r, i]).filter(([, i]) => allowed.includes(i)).map(([r, i]) => {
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
    if (!current || !current.revealedAt || (current.allowed && !current.allowed.includes(RATINGS.indexOf(r)))) {
      return;
    }
    const now = Date.now();
    const { look } = current;
    const logged = { mode: look.mode, photo: look.photo ? look.photo.file : null };
    if (look.choices) {
      logged.choices = look.choices.map((it) => it.id);
      logged.picked = look.picked;
    }
    if (look.mistakes !== undefined) {
      logged.mistakes = look.mistakes;
    }
    L.append('review', {
      set: deck.set, face: current.face, rating: r,
      ms_answer: current.revealedAt - current.shownAt, ms_total: now - current.shownAt,
      look: logged,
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
      if (current && current.kind === 'sense' && !current.revealedAt) {
        choose(Number(e.key) - 1);
      } else {
        rate(RATINGS[Number(e.key) - 1]);
      }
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
