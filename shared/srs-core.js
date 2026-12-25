// SRS core: the event log (shared/events.js) → FSRS state per scored face → today's
// plan. Pure functions over plain data, so node can test them (scripts/test-srs.mjs).
//
// The shape is problem-instantiation-tool's srs/schedule.py, copied rather than shared:
// `fold` rebuilds state from the ledger (state is never stored), and `planDay` builds
// the day: due faces first, least likely recalled first, then new items up to a budget.
// Two differences, both from the spec (docs/graph-order-test.md):
// - real timestamps with FSRS's minute-scale learning steps, because each review is
//   timed and same-session relearning is part of review cost;
// - fuzz off, so the same log always replays to the same state.
//
// Needs ts-fsrs's UMD build loaded first (global FSRS, shared/vendor/ts-fsrs-6.0.0.umd.js).

(function (root) {
  const DAY_START_HOUR = 4; // a "day" runs 04:00–04:00 local, so late sessions count as the same day
  const LEARN_AHEAD_MS = 20 * 60 * 1000; // show a learning-step face up to 20 min early when nothing else is due
  const DAY_MS = 24 * 60 * 60 * 1000;

  // opts.retention: the target recall probability (ts-fsrs request_retention); omitted,
  // ts-fsrs's default (0.9). Learning steps 10m → 1d: a card graduates only after a
  // next-day success, not after two Goods in one sitting (which jumped it to days/weeks).
  function scheduler(FSRS, opts) {
    const p = { enable_fuzz: false, learning_steps: ['10m', '1d'] };
    if (opts && opts.retention) {
      p.request_retention = opts.retention;
    }
    const f = FSRS.fsrs(FSRS.generatorParameters(p));
    // ts-fsrs graduates a card through the 1d step with its step counter still at 1, so a
    // later lapse skips the 10m relearning step (the index is past relearning_steps).
    // A graduated card starts its relearning from step 0.
    const next = f.next.bind(f);
    f.next = (card, t, r) => {
      const out = next(card, t, r);
      if (out.card.state === FSRS.State.Review) {
        out.card.learning_steps = 0;
      }
      return out;
    };
    return f;
  }

  const itemOf = (face) => face.split('#')[0];

  // `scope` picks the events that count: a set name (one deck's events), a predicate over
  // the event (several decks sharing one memory: srs/plan.js wordScope), or nothing (all).
  const inScope = (scope) => (typeof scope === 'function' ? scope : (e) => !scope || e.set === scope);

  // Every face's state from its review events, in time order.
  // Returns {face → {card, reviews, lapses, stumbles, ms, first, last}}.
  // `stumbles` counts Again once a face is past its first learning (in Review or
  // Relearning), since the item was last met outside the drill: a `met` event {set, item}
  // (the learner met the word on its page) resets it. planDay's cfg.leech reads it.
  function fold(FSRS, f, events, scope) {
    const out = {};
    const keep = inScope(scope);
    const log = events
      .filter((e) => (e.kind === 'review' || e.kind === 'met') && keep(e))
      .sort((a, b) => a.t - b.t);
    for (const e of log) {
      if (e.kind === 'met') {
        for (const [face, s] of Object.entries(out)) {
          if (itemOf(face) === e.item) {
            s.stumbles = 0;
          }
        }
        continue;
      }
      let s = out[e.face];
      if (!s) {
        s = out[e.face] = {
          card: FSRS.createEmptyCard(new Date(e.t)),
          reviews: 0, lapses: 0, stumbles: 0, ms: 0, first: e.t, last: e.t,
        };
      }
      const wasReview = s.card.state === FSRS.State.Review;
      const pastLearning = wasReview || s.card.state === FSRS.State.Relearning;
      s.card = f.next(s.card, new Date(e.t), e.rating).card;
      s.reviews++;
      s.lapses += wasReview && e.rating === FSRS.Rating.Again ? 1 : 0;
      s.stumbles += pastLearning && e.rating === FSRS.Rating.Again ? 1 : 0;
      s.ms += e.ms_total || 0;
      s.last = e.t;
    }
    return out;
  }

  function dayStart(now) {
    const d = new Date(now);
    if (d.getHours() < DAY_START_HOUR) {
      d.setDate(d.getDate() - 1);
    }
    d.setHours(DAY_START_HOUR, 0, 0, 0);
    return d.getTime();
  }

  // Today's plan for one deck.
  //   deck: a built atoms deck (items in teaching order, each with `faces`)
  //   state: fold() output; marks: LPEvents.marks(set) — "known" items are never introduced
  //   cfg: {newPerDay} and, each optional (omitted, the plan is as before):
  //     leech: n    a face with n stumbles (see fold) leaves the drill until its item is met
  //     maxLoad: n  no more new items than keep the faces due by the end of tomorrow under n
  //                 (each new item is reckoned at two faces)
  //     priority: [item id]  new items to introduce first, in this order
  // Returns {due: [face], ahead: [face], next: face|null, newItems: [item id], newLeft,
  // introducedToday, start, held: [face] (siblings waiting for tomorrow),
  // leeches: [face] (out of the drill), forecast (faces due by the end of tomorrow),
  // throttled (maxLoad cut today's new items)}.
  function planDay(f, deck, state, marks, now, cfg) {
    const start = dayStart(now);
    const leeches = cfg.leech
      ? deck.items.flatMap((it) => it.faces).filter((face) => state[face] && state[face].stumbles >= cfg.leech)
      : [];
    const out = new Set(leeches);
    // One face per item per day. A face whose sibling was already reviewed today waits
    // until tomorrow: shown straight after its sibling it is answered from short-term
    // memory (the sibling's back holds its answer), and siblings rated alike would
    // otherwise stay due on the same day for good (fuzz is off). A face reviewed today
    // itself (a learning step, a relapse) is never held back.
    const touched = (face) => state[face] && state[face].last >= start;
    const held = new Set();
    for (const it of deck.items) {
      if (it.faces.some(touched)) {
        it.faces.filter((face) => !touched(face)).forEach((face) => held.add(face));
      }
    }
    const faces = deck.items
      .flatMap((it) => it.faces.map((face) => ({ face, item: it.id })))
      .filter(({ face }) => !held.has(face) && !out.has(face));

    const due = faces
      .filter(({ face }) => state[face] && state[face].card.due.getTime() <= now)
      // FSRS counts elapsed time in whole days, so same-day learning faces all read
      // R = 1: ties go to the one due longest ago.
      .map(({ face }) => ({ face, r: f.retrievability(state[face].card, new Date(now)), due: state[face].card.due.getTime() }))
      .sort((a, b) => a.r - b.r || a.due - b.due || (a.face < b.face ? -1 : 1))
      .map((x) => x.face);

    const introducedToday = deck.items.filter((it) => {
      const firsts = it.faces.map((face) => state[face] && state[face].first).filter(Boolean);
      return firsts.length && Math.min(...firsts) >= start;
    }).length;
    const byBudget = Math.max(0, cfg.newPerDay - introducedToday);
    const horizon = start + 2 * DAY_MS;
    const forecast = deck.items.flatMap((it) => it.faces)
      .filter((face) => state[face] && !out.has(face) && state[face].card.due.getTime() < horizon).length;
    const byLoad = cfg.maxLoad ? Math.floor(Math.max(0, cfg.maxLoad - forecast) / 2) : Infinity;
    const newLeft = Math.min(byBudget, byLoad);
    const rank = new Map((cfg.priority || []).map((id, i) => [id, i]));
    const newItems = deck.items
      .filter((it) => marks[it.id] !== 'known' && it.faces.every((face) => !state[face]))
      .map((it, i) => ({ it, i, r: rank.has(it.id) ? rank.get(it.id) : Infinity }))
      .sort((a, b) => a.r - b.r || a.i - b.i)
      .slice(0, newLeft)
      .map(({ it }) => it.id);

    // Learning faces due within LEARN_AHEAD_MS, soonest first: shown only when nothing
    // is due now and no new item is left.
    const ahead = faces
      .filter(({ face }) => {
        const s = state[face];
        return s && s.card.due.getTime() > now && s.card.due.getTime() <= now + LEARN_AHEAD_MS;
      })
      .sort((a, b) => state[a.face].card.due - state[b.face].card.due)
      .map((x) => x.face);

    // Faces not yet seen of items started on an earlier day (an item's recall face, the
    // day after its recognise face): they finish the item's introduction before the next
    // new item.
    const pending = faces
      .filter(({ face, item }) => !state[face]
        && deck.items.find((it) => it.id === item).faces.some((g) => state[g]))
      .map((x) => x.face);

    let next = due[0] || pending[0] || null;
    if (!next && newItems.length) {
      next = deck.items.find((it) => it.id === newItems[0]).faces[0];
    }
    if (!next && ahead.length) {
      next = ahead[0];
    }

    return {
      due, pending, ahead, next, newItems, newLeft, introducedToday, start, held: [...held],
      leeches, forecast, throttled: byLoad < byBudget,
    };
  }

  // Today's totals straight from the log (reviews and seconds), for the header.
  function todayTotals(events, scope, now) {
    const start = dayStart(now);
    const keep = inScope(scope);
    let reviews = 0;
    let ms = 0;
    for (const e of events) {
      if (e.kind === 'review' && keep(e) && e.t >= start) {
        reviews++;
        ms += e.ms_total || 0;
      }
    }
    return { reviews, ms };
  }

  // Items whose every face has graduated (FSRS Review state, not a leech) and was last
  // passed at least a day after it was first seen: the "you know these now" count. The
  // first Good already puts a card in Review (the 1d learning step), so Review alone
  // would count a letter as known after one sitting.
  const KNOWN_AFTER_MS = 20 * 60 * 60 * 1000;
  function knownItems(FSRS, deck, state, leeches) {
    const out = new Set(leeches || []);
    const known = (s) => s && s.card.state === FSRS.State.Review && s.last - s.first >= KNOWN_AFTER_MS;
    return deck.items
      .filter((it) => it.faces.every((face) => known(state[face]) && !out.has(face)))
      .map((it) => it.id);
  }

  const api = { scheduler, inScope, fold, planDay, todayTotals, dayStart, knownItems, LEARN_AHEAD_MS };
  if (typeof module === 'object' && module.exports) {
    module.exports = api;
  } else {
    root.LPSrs = api;
  }
})(typeof self !== 'undefined' ? self : this);
