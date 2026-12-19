// What a deck would show next, shared by the reviewers (srs.js, words.js) and the /srs/ hub,
// so the hub's "a round is ready" is the reviewer's own answer. Reads the log
// (shared/events.js) through the core (shared/srs-core.js); no DOM.
//
// LPPlan.words(deck, now)    a graph word deck (srs/decks/<name>.json)
// LPPlan.letters(deck, now)  a letter deck (atoms/<lang>/deck.json); no leeches yet: a letter
//                            has no topic page to meet it on again
// Each returns {f, state, known: Set, plan}; LPPlan.nextDue(plan, state, now) is the
// soonest time a face outside the drill's leeches comes due (null if none).

(function (root) {
  const FSRS = root.FSRS;
  const S = root.LPSrs;
  const L = root.LPEvents;

  const WORDS = { newPerDay: 10, round: 15, maxLoad: 30, leech: 3, retentions: [0.85, 0.9, 0.95] };
  const LETTERS = { newPerDay: 10, round: 15, maxLoad: 30 };

  function retention(set) {
    const s = L.all((e) => e.kind === 'setting' && e.set === set && e.key === 'retention').pop();
    return s && WORDS.retentions.includes(s.value) ? s.value : 0.9;
  }

  // Words met on the topic page, most recent first (planDay's cfg.priority); each word's
  // glyphs follow it.
  function metOrder(set) {
    const seen = new Set();
    return L.all((e) => e.kind === 'met' && e.set === set).reverse()
      .map((e) => e.item)
      .flatMap((id) => (id.startsWith('w:') ? [id, ...[...id.slice(2)].map((g) => `g:${g}`)] : [id]))
      .filter((id) => !seen.has(id) && seen.add(id));
  }

  // What the drill may show today: the deck minus the items still being context.
  // - a sentence waits until every deck word in it is known;
  // - a glyph waits until a word holding it was first reviewed before today.
  function drillDeck(deck, state, known, now) {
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

  function words(deck, now) {
    const f = S.scheduler(FSRS, { retention: retention(deck.set) });
    const state = S.fold(FSRS, f, L.all(), deck.set);
    const known = new Set(S.knownItems(FSRS, deck, state));
    const plan = S.planDay(f, drillDeck(deck, state, known, now), state, L.marks(deck.set), now,
      { newPerDay: WORDS.newPerDay, maxLoad: WORDS.maxLoad, leech: WORDS.leech, priority: metOrder(deck.set) });
    return { f, state, known, plan };
  }

  // Plain mode asks one question, letter → its sound: only the #recognise faces of letters
  // that have a sound clip. Other faces stay in the log, just not scheduled.
  function plainLetters(deck) {
    return { ...deck, items: deck.items
      .filter((it) => it.audio && it.audio.sound)
      .map((it) => ({ ...it, faces: it.faces.filter((face) => face.endsWith('#recognise')) })) };
  }

  function letters(deck, now) {
    const f = S.scheduler(FSRS, { retention: retention(deck.set) });
    const state = S.fold(FSRS, f, L.all(), deck.set);
    const known = new Set(S.knownItems(FSRS, deck, state));
    const plan = S.planDay(f, deck, state, L.marks(deck.set), now,
      { newPerDay: LETTERS.newPerDay, maxLoad: LETTERS.maxLoad });
    return { f, state, known, plan };
  }

  // Only faces still in the deck: the log keeps faces a rebuild dropped (工#parts).
  function nextDue(plan, state, now, deck) {
    const live = new Set(deck.items.flatMap((it) => it.faces));
    const dues = Object.entries(state).filter(([face]) => live.has(face) && !plan.leeches.includes(face))
      .map(([, s]) => s.card.due.getTime()).filter((t) => t > now);
    return dues.length ? Math.min(...dues) : null;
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

  root.LPPlan = { WORDS, LETTERS, retention, metOrder, drillDeck, words, plainLetters, letters, nextDue, fmtInterval };
})(typeof self !== 'undefined' ? self : this);
