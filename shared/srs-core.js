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

  function scheduler(FSRS) {
    return FSRS.fsrs(FSRS.generatorParameters({ enable_fuzz: false }));
  }

  // Every face's state from its review events, in time order.
  // Returns {face → {card, reviews, lapses, ms, first, last}}.
  function fold(FSRS, f, events, set) {
    const out = {};
    const reviews = events
      .filter((e) => e.kind === 'review' && (!set || e.set === set))
      .sort((a, b) => a.t - b.t);
    for (const e of reviews) {
      let s = out[e.face];
      if (!s) {
        s = out[e.face] = {
          card: FSRS.createEmptyCard(new Date(e.t)),
          reviews: 0, lapses: 0, ms: 0, first: e.t, last: e.t,
        };
      }
      const wasReview = s.card.state === FSRS.State.Review;
      s.card = f.next(s.card, new Date(e.t), e.rating).card;
      s.reviews++;
      s.lapses += wasReview && e.rating === FSRS.Rating.Again ? 1 : 0;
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
  //   cfg: {newPerDay}
  // Returns {due: [face], ahead: [face], next: face|null, newItems: [item id], newLeft,
  // introducedToday, start, held: [face] (siblings waiting for tomorrow)}.
  function planDay(f, deck, state, marks, now, cfg) {
    const start = dayStart(now);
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
      .filter(({ face }) => !held.has(face));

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
    const newLeft = Math.max(0, cfg.newPerDay - introducedToday);
    const newItems = deck.items
      .filter((it) => marks[it.id] !== 'known' && it.faces.every((face) => !state[face]))
      .slice(0, newLeft)
      .map((it) => it.id);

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

    return { due, pending, ahead, next, newItems, newLeft, introducedToday, start, held: [...held] };
  }

  // Today's totals straight from the log (reviews and seconds), for the header.
  function todayTotals(events, set, now) {
    const start = dayStart(now);
    let reviews = 0;
    let ms = 0;
    for (const e of events) {
      if (e.kind === 'review' && e.set === set && e.t >= start) {
        reviews++;
        ms += e.ms_total || 0;
      }
    }
    return { reviews, ms };
  }

  const api = { scheduler, fold, planDay, todayTotals, dayStart, LEARN_AHEAD_MS };
  if (typeof module === 'object' && module.exports) {
    module.exports = api;
  } else {
    root.LPSrs = api;
  }
})(typeof self !== 'undefined' ? self : this);
