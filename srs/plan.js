// What a deck would show next, shared by the reviewers (srs.js, words.js) and the /srs/ hub,
// so the hub's "a round is ready" is the reviewer's own answer. Reads the log
// (shared/events.js) through the core (shared/srs-core.js); no DOM.
//
// LPPlan.words(deck, now)    a graph word deck (srs/decks/<name>.json), or LPPlan.mix(decks)
// LPPlan.letters(deck, now)  a letter deck (atoms/<lang>/deck.json); no leeches yet: a letter
//                            has no topic page to meet it on again
// Each returns {f, state, known: Set, plan}; LPPlan.nextDue(plan, state, now) is the
// soonest time a face outside the drill's leeches comes due (null if none).
//
// One memory per language (board: deck-tells-and-linking-sentences). A word deck's set is
// `<lang>-<name>` (cn-chong); its state is folded from every word deck of that language
// (wordScope), so 蜂 learned in 虫 is known wherever it turns up. Item ids (w:蜂, g:虫) are
// the same across decks; the language prefix keeps a later JP 昆虫 apart from the CN one.
// Letter decks (`<lang>-letters`) keep their own memory. A topic deck introduces its words;
// the mixed deck (mix) only reviews, interleaving every word deck so no deck's theme is
// the answer.

(function (root) {
  const FSRS = root.FSRS;
  const S = root.LPSrs;
  const L = root.LPEvents;

  const WORDS = { newPerDay: 10, round: 15, maxLoad: 30, leech: 3, retentions: [0.85, 0.9, 0.95] };
  const LETTERS = { newPerDay: 10, round: 15, maxLoad: 30 };

  // The events that make up a word deck's memory: every word deck of its language.
  function wordScope(lang) {
    return (e) => typeof e.set === 'string' && e.set.startsWith(lang + '-') && e.set !== lang + '-letters';
  }

  // The retention target: the latest setting in `scope` (a set name or wordScope).
  function retention(scope) {
    const keep = S.inScope(scope);
    const s = L.all((e) => e.kind === 'setting' && e.key === 'retention' && keep(e)).pop();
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
  // - a sentence waits until every deck word in it is known, and all but at most one of its
  //   words from the language's other decks (`others`: a linking sentence is i+1), judged on
  //   the shared memory: 蜗牛背着自己的壳 waits in 壳 until 蜗牛 is known or the only gap;
  //   a naming sentence (`names`, "say it without the word") waits for its word too;
  //   a `free` line (data/build-word-deck.py: private, no deck word) waits for nothing;
  // - a glyph waits until a word holding it was first reviewed before today.
  function drillDeck(deck, state, known, now) {
    const start = S.dayStart(now);
    const begun = (it) => it.faces.some((face) => state[face]);
    // another deck's word, known if it has been reviewed and every face it has is known
    const knownElsewhere = (id) => {
      const faces = Object.keys(state).filter((face) => face.startsWith(`${id}#`));
      return faces.length > 0 && S.knownItems(FSRS, { items: [{ id, faces }] }, state).length > 0;
    };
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
          // a free line (a private deck's line with no deck word in it) waits for nothing
          if (it.free) {
            return true;
          }
          // a naming sentence (#name) also waits for the word it describes
          const need = it.names ? [...it.words, it.names] : it.words;
          return need.length > 0 && need.every((id) => known.has(id))
            && (it.others || []).filter((id) => !knownElsewhere(id)).length <= 1;
        }
        if (it.kind === 'glyph') {
          return begun(it) || metBefore.has(it.text);
        }
        return true;
      }),
    };
  }

  function words(deck, now) {
    const scope = wordScope(deck.lang);
    const f = S.scheduler(FSRS, { retention: retention(scope) });
    const state = S.fold(FSRS, f, L.all(), scope);
    const known = new Set(S.knownItems(FSRS, deck, state));
    const plan = S.planDay(f, drillDeck(deck, state, known, now), state, L.marks(scope), now,
      { newPerDay: deck.mixed ? 0 : WORDS.newPerDay, maxLoad: WORDS.maxLoad, leech: WORDS.leech,
        priority: metOrder(deck.set) });
    return { f, state, known, plan };
  }

  // Every word deck of one language as one review-only deck: each item once (the first deck
  // holding it), carrying `home` (its deck's set, page, title) for logging and page links.
  function mix(decks) {
    const lang = decks[0].lang;
    const seen = new Set();
    const items = [];
    for (const d of decks.filter((x) => x.lang === lang)) {
      for (const it of d.items) {
        if (!seen.has(it.id)) {
          seen.add(it.id);
          items.push({ ...it, home: { set: d.set, page: d.page, title: d.title } });
        }
      }
    }
    return { set: `${lang}-mix`, lang, title: '混合', page: null, goals: [], mixed: true, items };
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

  // The word decks this browser may load, [{name, url}]: the public list (srs/decks/), then,
  // once signed in (shared/nav.js: lp-sync, or lp-private after a class page), the private
  // list behind the /class/ login (addons/lessons/web/decks/, built by build-word-deck.py).
  async function deckList() {
    const get = (url) => fetch(url, { credentials: 'same-origin' }).then((r) => (r.ok ? r.json() : [])).catch(() => []);
    const out = (await get('decks/index.json')).map((name) => ({ name, url: `decks/${name}.json` }));
    let signed = false;
    try { signed = !!localStorage.getItem('lp-sync') || localStorage.getItem('lp-private') === '1'; } catch { /* no storage */ }
    if (signed) {
      const taken = new Set(out.map((d) => d.name));
      for (const name of await get('/class/decks/index.json')) {
        if (!taken.has(name)) {
          out.push({ name, url: `/class/decks/${name}.json` });
        }
      }
    }
    return out;
  }

  root.LPPlan = { deckList, WORDS, LETTERS, wordScope, retention, mix, metOrder, drillDeck, words, plainLetters, letters, nextDue, fmtInterval };
})(typeof self !== 'undefined' ? self : this);
