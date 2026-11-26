// /srs/ review page: one deck at a time (?deck=ru). The log (shared/events.js) is the
// only state; every render replays it (shared/srs-core.js) and asks for the next face.
//
// A face is shown front first; Space (or the turn-over button) reveals the back with the
// letter's name, sound and anchor words, and logs the anchors as exposure. Rating 1–4 logs a
// review with two timings: ms_answer (shown → revealed, the thinking time) and ms_total
// (shown → rated, the review cost the spec's primary metric sums).
//
// Anchors are display only: they never become scored items (docs/graph-order-test.md H).
//
// Chrome is the target language's own words (profile.ui), each with an icon that fades out
// as the word gets used, so the word itself becomes the instruction. The glossary drawer
// (📖, or G) lists them with romanisation; a word's English gloss shows only on a click,
// which logs a `gloss` event (when they stop, the word is known).
//
// Audio (audio/<lang>/<key>.mp3, keys stamped by build-atoms.py): the write card's prompt
// is the letter's sound, played on show; name, sound and anchor words play on click; and
// a UI word is spoken when its button or key is used (🔈 in the bar turns that off), so
// the word's sound becomes the action.
//
// Every showing gets a random look (one of the profile's webfonts, tint, shape, tilt,
// layout), so recall doesn't lean on one rendering. The look is logged with the review.
//
// That is the full mode (?mode=full). The default is the plain mode (user, 2026-11-25: the
// unknowns piled up into an ugh field; ask one clear thing at a time). It asks one question,
// letter → its sound: only the #recognise faces of letters that have a sound clip, one fixed
// font and look, the letter alone (no joining forms), 🔈? as the prompt, and a back that is
// the clip with a replay button. No target-language chrome, IPA, name or anchors; ratings are
// 1–4 with symbols. Its look is logged as {mode: 'plain', font}.

(function () {
  const DECKS = ['ru', 'ar']; // atoms/<lang>/deck.json; a missing deck is skipped
  const NEW_PER_DAY = 10;
  const FADE = [20, 50]; // a UI word's icon fades from full to gone between these many uses
  const FSRS = window.FSRS;
  const S = window.LPSrs;
  const L = window.LPEvents;
  const f = S.scheduler(FSRS);
  const RATINGS = [
    { r: FSRS.Rating.Again, key: 'again', cls: 'again' },
    { r: FSRS.Rating.Hard, key: 'hard', cls: 'hard' },
    { r: FSRS.Rating.Good, key: 'good', cls: 'good' },
    { r: FSRS.Rating.Easy, key: 'easy', cls: 'easy' },
  ];
  const HUES = [0, 30, 50, 90, 140, 180, 210, 250, 290, 330];
  const pick = (xs) => xs[Math.floor(Math.random() * xs.length)];
  const PLAIN = new URLSearchParams(location.search).get('mode') !== 'full';
  const PLAIN_RATINGS = ['✗', '～', '✓', '✓✓'];

  const $ = (id) => document.getElementById(id);
  let deck = null;
  let lang = null;
  let current = null; // {face, item, kind, look, card, shownAt, revealedAt}
  let timer = null;
  let uses = {}; // UI word → times shown so far (from the log)
  let photos = {}; // anchor audio key → file in atoms/<lang>/photos/ (local only; else the emoji)
  let speakUi = true; // say UI words when used (per-viewer setting)
  try {
    speakUi = localStorage.getItem('lp-srs-speak-ui') !== 'off';
  } catch {
    /* storage blocked: keep the default */
  }
  let playing = null;

  // Play one clip; resolves false if it can't (missing clip, autoplay blocked).
  function play(key) {
    if (!key) {
      return Promise.resolve(false);
    }
    if (playing) {
      playing.pause();
    }
    playing = new Audio(`../audio/${lang}/${key}.mp3`);
    return playing.play().then(() => true, () => false);
  }

  // A UI word is spoken as you use it, so its sound becomes the action, until its icon
  // starts to fade (FADE[0] uses); after that only the glossary plays it.
  function sayUi(key) {
    if (speakUi && deck.profile.ui[key] && (uses[key] || 0) < FADE[0]) {
      play(deck.profile.ui[key].audio);
    }
  }

  // A small speaker button for a clip.
  function speaker(key, label) {
    if (!key) {
      return null;
    }
    const b = el('button', { type: 'button', class: 'speak', 'aria-label': label || 'play' }, '🔊');
    b.addEventListener('click', (e) => {
      e.stopPropagation();
      play(key);
    });
    return b;
  }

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

  // How often each UI word has been on screen, from the log. Every review showed the
  // turn-over button, the four ratings, the name label and the words label; the prompt
  // depends on the face, "new" counts first reviews, "done" counts days reviewed.
  function countUses(state) {
    const reviews = L.all((e) => e.kind === 'review' && e.set === deck.set);
    const n = reviews.length;
    return {
      show: n, again: n, hard: n, good: n, easy: n, name: n, words: n,
      sound: reviews.filter((e) => e.face.endsWith('#recognise')).length,
      write: reviews.filter((e) => e.face.endsWith('#recall')).length,
      new: Object.keys(state).length,
      done: new Set(reviews.map((e) => S.dayStart(e.t))).size,
    };
  }

  function iconOpacity(key) {
    const n = uses[key] || 0;
    return Math.max(0, Math.min(1, (FADE[1] - n) / (FADE[1] - FADE[0])));
  }

  // A UI word: its icon (fading with use) and the word in the target language.
  function uiWord(key, cls) {
    const w = deck.profile.ui[key];
    const op = iconOpacity(key);
    return el('span', { class: 'ui-word' + (cls ? ' ' + cls : ''), 'data-key': key, 'data-audio': w.audio || null },
      op > 0 ? el('span', { class: 'ui-icon', 'aria-hidden': 'true', style: `opacity:${op.toFixed(2)}` }, w.icon) : null,
      el('span', { lang, dir: deck.profile.dir }, w.word));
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

  // An anchor's pictures, shown only after the card is turned, so several can sit side by
  // side without giving the answer away: our own drawing (atoms/<lang>/art/, committed) and
  // the local photo, if any; the emoji only when there is neither.
  function anchorPics(a) {
    const pics = [];
    if (a.art) {
      pics.push(el('img', { class: 'pic art', alt: '', src: `../atoms/${lang}/${a.art}` }));
    }
    // photos/index.json: {key: [file, …]}, lead first (an older index has one file per key).
    [].concat(photos[a.audio] || []).forEach((f) => {
      pics.push(el('img', { class: 'pic photo', alt: '', src: `../atoms/${lang}/photos/${f}` }));
    });
    return pics.length ? pics : [el('span', { class: 'pic', 'aria-hidden': 'true' }, a.pic)];
  }

  function anchorsList(item) {
    return el('ul', { class: 'srs-anchors' }, item.anchors.map((a) =>
      el('li', { title: a.note || null, class: a.audio ? 'plays' : null, 'data-audio': a.audio || null },
        el('span', { class: 'pics' }, ...anchorPics(a)),
        el('span', { lang, dir: deck.profile.dir }, marked(a.word, item)),
        el('span', { class: 'tr' }, a.translit))));
  }

  function glyphBlock(item) {
    const g = el('div', { class: 'srs-glyph', lang, dir: deck.profile.dir }, item.glyph);
    if (item.lower && item.lower !== item.glyph) {
      g.append(el('span', { class: 'lower' }, item.lower));
    }
    const blocks = [g];
    if (item.forms && !PLAIN) {
      // Positions read from where the joining stroke is, not from English labels.
      blocks.push(el('div', { class: 'srs-forms', lang, dir: 'rtl' },
        ['isolated', 'initial', 'medial', 'final'].filter((k) => item.forms[k]).map((k) =>
          el('span', { title: k }, item.forms[k]))));
    }
    return blocks;
  }

  // The write card's prompt varies per showing (look.cue, logged with the review): the
  // sound clip alone, the IPA alone, or both. So the IPA is learnt along the way, and the
  // log can tell whether an IPA-only prompt is harder. Without a sound clip (the Russian
  // signs) the cue is always the IPA; if the clip won't play, the IPA is shown and the look
  // records cue_fallback.
  function cueMode(item) {
    return item.audio && item.audio.sound ? pick(['audio', 'ipa', 'both']) : 'ipa';
  }

  function cueBlock(item, look) {
    const ipa = el('div', { class: 'srs-cue' }, el('span', { class: 'ipa' }, `/${item.ipa}/`));
    if (look.cue === 'ipa') {
      return ipa;
    }
    const key = item.audio.sound;
    const big = el('button', { type: 'button', class: 'srs-cue-play', 'aria-label': 'play the sound' }, '🔊');
    const box = el('div', null, big, look.cue === 'both' ? ipa : null);
    big.addEventListener('click', () => play(key));
    play(key).then((ok) => {
      if (!ok && look.cue === 'audio') {
        look.cue_fallback = true;
        box.append(ipa);
      }
    });
    return box;
  }

  function backBlock(item) {
    return el('div', { class: 'srs-back' },
      el('div', { class: 'srs-name' },
        uiWord('name', 'label'),
        el('span', { lang, dir: deck.profile.dir }, item.name),
        speaker(item.audio && item.audio.name, 'play the name'),
        el('span', { class: 'tr' }, item.translit),
        el('span', { class: 'ipa' }, `/${item.ipa}/`),
        speaker(item.audio && item.audio.sound, 'play the sound')),
      item.note ? el('p', { class: 'srs-note' }, item.note) : null,
      el('div', { class: 'srs-words' }, uiWord('words', 'label')),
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

  // ---- the card's look ----

  function newLook() {
    if (PLAIN) {
      return { mode: 'plain', font: deck.profile.fonts[0].family, italic: false, hue: 40, radius: 12, tilt: 0, align: 'center', label: 'top' };
    }
    const font = pick(deck.profile.fonts);
    return {
      font: font.family,
      italic: !!font.italic,
      hue: pick(HUES),
      radius: pick([0, 6, 14, 24, 40]),
      tilt: pick([-2, -1, 0, 0, 1, 2]),
      align: pick(['start', 'center', 'end']),
      label: pick(['top', 'bottom']),
    };
  }

  function applyLook(look) {
    const c = $('card');
    c.style.setProperty('--look-font', `"${look.font}"`);
    c.style.setProperty('--look-style', look.italic ? 'italic' : 'normal');
    c.style.setProperty('--look-hue', look.hue);
    c.style.setProperty('--look-radius', look.radius + 'px');
    c.style.setProperty('--look-tilt', look.tilt + 'deg');
    c.dataset.align = look.align;
    c.dataset.label = look.label;
  }

  // Load the look's font for this item's text before the card shows, so the timing starts
  // on the real rendering, not a fallback swap.
  async function loadFont(look, item) {
    const text = [item.glyph, item.lower, ...Object.values(item.forms || {})].filter(Boolean).join('');
    try {
      await document.fonts.load(`${look.italic ? 'italic ' : ''}48px "${look.font}"`, text);
    } catch {
      /* the fallback font is fine */
    }
  }

  // ---- the review loop ----

  async function render() {
    clearTimeout(timer);
    let now = Date.now();
    const state = S.fold(FSRS, f, L.all(), deck.set);
    const plan = S.planDay(f, deck, state, L.marks(deck.set), now, { newPerDay: NEW_PER_DAY });
    uses = countUses(state);
    stats(plan, state);

    if (!plan.next) {
      current = null;
      const dues = Object.values(state).map((s) => s.card.due.getTime()).filter((t) => t > now);
      const soonest = dues.length ? Math.min(...dues) : null;
      $('card').removeAttribute('style');
      $('card').replaceChildren(el('div', { class: 'srs-done' },
        el('p', null, PLAIN ? '✓' : uiWord('done')),
        el('p', null, soonest ? `⏱ ${fmtInterval(soonest - now)}` : '—')));
      $('actions').replaceChildren();
      if (soonest && soonest - now < 6 * 3600 * 1000) {
        timer = setTimeout(render, soonest - now + 500);
      }
      return;
    }

    const item = deck.items.find((it) => it.faces.includes(plan.next));
    const kind = plan.next.split('#')[1];
    const look = newLook();
    if (kind === 'recall') {
      look.cue = cueMode(item);
    }
    const isNew = !state[plan.next];
    current = null; // no reveal or rating while the font loads
    await loadFont(look, item);
    now = Date.now();
    current = { face: plan.next, item, kind, look, card: state[plan.next] ? state[plan.next].card : null, shownAt: now };
    applyLook(look);
    if (PLAIN) {
      $('card').replaceChildren(
        el('div', { class: 'srs-kind', 'aria-label': 'What does it sound like?' }, '🔈 ?', isNew ? el('span', { class: 'new' }, '✨') : null),
        ...glyphBlock(item));
      $('actions').replaceChildren(el('button', { class: 'show', type: 'button', id: 'showBtn', 'aria-label': 'Hear it' }, '🔊'));
    } else {
      $('card').replaceChildren(
        el('div', { class: 'srs-kind' }, uiWord(kind === 'recognise' ? 'sound' : 'write'), isNew ? uiWord('new', 'new') : null),
        ...(kind === 'recognise' ? glyphBlock(item) : [cueBlock(item, look)]));
      $('actions').replaceChildren(el('button', { class: 'show', type: 'button', id: 'showBtn' }, uiWord('show')));
    }
    $('showBtn').addEventListener('click', reveal);
  }

  function reveal() {
    if (!current || current.revealedAt) {
      return;
    }
    const now = Date.now();
    current.revealedAt = now;
    if (!PLAIN) {
      sayUi('show');
    }
    const { item, kind } = current;
    const card = current.card || FSRS.createEmptyCard(new Date(now));
    if (PLAIN) {
      const again = el('button', { type: 'button', class: 'srs-cue-play', 'aria-label': 'play again' }, '🔊');
      again.addEventListener('click', () => play(item.audio.sound));
      $('card').append(el('div', { class: 'srs-back' }, again));
      play(item.audio.sound);
      $('actions').replaceChildren(...RATINGS.map(({ r, cls }, i) => {
        const nextDue = f.next(card, new Date(now), r).card.due.getTime();
        const b = el('button', { class: cls, type: 'button' },
          el('span', { class: 'key' }, i + 1),
          el('span', { class: 'plain-rate' }, PLAIN_RATINGS[i]),
          el('small', null, fmtInterval(nextDue - now)));
        b.addEventListener('click', () => rate(r));
        return b;
      }));
      return;
    }
    if (kind === 'recall') {
      $('card').append(...glyphBlock(item));
    }
    $('card').append(backBlock(item));
    L.append('exposure', { set: deck.set, item: item.id, anchors: item.anchors.map((a) => a.word) });

    const digits = [...deck.profile.digits];
    $('actions').replaceChildren(...RATINGS.map(({ r, key, cls }, i) => {
      const nextDue = f.next(card, new Date(now), r).card.due.getTime();
      const b = el('button', { class: cls, type: 'button' },
        el('span', { class: 'key' }, digits[i]),
        uiWord(key),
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
    if (!PLAIN) {
      sayUi(RATINGS.find((x) => x.r === r).key);
    }
    L.append('review', {
      set: deck.set, face: current.face, rating: r,
      ms_answer: current.revealedAt - current.shownAt, ms_total: now - current.shownAt,
      look: current.look,
    });
    current = null;
    render();
  }

  // ---- the glossary drawer ----

  function buildGlossary() {
    $('glossList').replaceChildren(...Object.entries(deck.profile.ui).map(([key, w]) => {
      const gloss = el('span', { class: 'gloss', hidden: '' }, w.gloss);
      const btn = el('button', { type: 'button', class: 'reveal', title: 'English' }, '?');
      btn.addEventListener('click', () => {
        gloss.hidden = false;
        btn.hidden = true;
        L.append('gloss', { set: deck.set, word: key });
      });
      return el('li', null,
        el('span', { class: 'ui-icon', 'aria-hidden': 'true' }, w.icon),
        el('span', { class: 'word', lang, dir: deck.profile.dir }, w.word, ' ', speaker(w.audio)),
        el('span', { class: 'tr' }, w.translit),
        btn, gloss);
    }));
  }

  function toggleGlossary(open) {
    const g = $('glossary');
    const want = open === undefined ? g.hidden : open;
    if (want && g.hidden) {
      buildGlossary(); // glosses start hidden on every open
    }
    g.hidden = !want;
    $('glossBtn').setAttribute('aria-expanded', String(want));
  }

  // Clicking a UI word on the card or an anchor word plays it.
  $('card').addEventListener('click', (e) => {
    const t = e.target.closest('[data-audio]');
    if (t) {
      play(t.dataset.audio);
    }
  });

  function setSpeak(on) {
    speakUi = on;
    $('speakBtn').textContent = on ? '🔈' : '🔇';
    $('speakBtn').setAttribute('aria-pressed', String(on));
    try {
      localStorage.setItem('lp-srs-speak-ui', on ? 'on' : 'off');
    } catch {
      /* not remembered */
    }
  }
  $('speakBtn').addEventListener('click', () => setSpeak(!speakUi));

  $('glossBtn').addEventListener('click', () => toggleGlossary());
  $('glossClose').addEventListener('click', () => toggleGlossary(false));

  document.addEventListener('keydown', (e) => {
    if (e.target.closest && e.target.closest('input, textarea')) {
      return;
    }
    if ((e.key === 'g' || e.key === 'G') && !PLAIN) {
      toggleGlossary();
    } else if (e.key === 'Escape') {
      toggleGlossary(false);
    } else if (e.key === ' ' || e.key === 'Enter') {
      e.preventDefault();
      reveal();
    } else if (['1', '2', '3', '4'].includes(e.key)) {
      rate(Number(e.key));
    } else if (deck && [...deck.profile.digits].includes(e.key)) {
      rate([...deck.profile.digits].indexOf(e.key) + 1);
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
    [lang, deck] = found.find(([d]) => d === want) || found[0];
    if (PLAIN) {
      // One question: letter → sound. Other faces stay in the log, just not scheduled.
      deck = { ...deck, items: deck.items
        .filter((it) => it.audio && it.audio.sound)
        .map((it) => ({ ...it, faces: it.faces.filter((face) => face.endsWith('#recognise')) })) };
      $('glossBtn').hidden = true;
      $('speakBtn').hidden = true;
    }
    document.documentElement.lang = lang;
    try {
      // Personal photos for the anchors (scripts/fetch-anchor-photos.py): local only, never
      // deployed, so on the box this 404s and the emoji stay.
      const res = await fetch(`../atoms/${lang}/photos/index.json`);
      photos = res.ok ? await res.json() : {};
    } catch {
      photos = {};
    }
    document.title = `Review · ${deck.profile.endonym}`;
    const q = PLAIN ? '' : '&mode=full';
    $('decks').replaceChildren(...found.map(([d, dk]) =>
      el('a', { href: `?deck=${d}${q}`, 'aria-current': d === lang ? 'page' : null, lang: d }, dk.profile.endonym)));
    // LRM between digits: Arabic-Indic digits joined by bare spaces read right to left.
    setSpeak(speakUi);
    $('keys').textContent = PLAIN ? '␣ 🔊 · 1 2 3 4' : `␣ ↻ · ${[...deck.profile.digits].join(' ‎')} · G 📖`;
    if (!L.persistent) {
      $('warn').hidden = false;
      $('warn').textContent = 'This browser is not keeping storage for this page: reviews will be lost when it closes. Export the log before leaving.';
    }
    render();
  }

  start();
})();
