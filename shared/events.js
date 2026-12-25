// The learner's event log: append-only, in this browser's localStorage.
//
// Every learner state (FSRS card per scored face, known/learning marks, exposure) is
// rebuilt by replaying this list. Nothing derived is stored. That's the shape of
// problem-instantiation-tool's evidence ledger, copied (docs/graph-order-test.md,
// Technology). Persisting progress means persisting this list, so export/import is the
// backup and the way data reaches offline analysis.
//
// An event is {id, t, kind, ...}: `t` is epoch ms, `id` is unique. Kinds in use:
//   review   {set, face, rating 1–4, ms_answer, ms_total}  one scored review
//   exposure {set, item, anchors:[word]}  anchors shown on a card or page (not scored)
//   mark     {set, item, status: "known" | "learning" | null}  a learner toggle
//   flag     {set, item, reason}  outside exposure, a broken card, …
//   patch    {set, item, note}  a hot-patch to a card (spec section E)
//   met      {set, item, src: "tap" | "link"}  the learner met the item on its topic page
//            (srs-core fold: resets its stumbles, so a resting leech comes back)
//   setting  {set, key, value}  a learner setting, e.g. key "retention" (the FSRS target)
// New kinds may be added; replay ignores kinds it doesn't know.
//
// Storage can be missing or throw (private window, cleared site data); the log then
// lives in memory for the page's lifetime and says so via `LPEvents.persistent`.

(function () {
  const KEY = 'lp-events-v1';
  let memory = null; // in-memory fallback when localStorage is unusable

  function load() {
    if (memory) {
      return memory;
    }
    try {
      const raw = localStorage.getItem(KEY);
      return raw ? JSON.parse(raw) : [];
    } catch {
      memory = [];
      return memory;
    }
  }

  function save(list) {
    if (memory) {
      memory = list;
      return;
    }
    try {
      localStorage.setItem(KEY, JSON.stringify(list));
    } catch {
      memory = list; // quota or blocked: keep going in memory
    }
  }

  function newId(t) {
    return t.toString(36) + '-' + Math.random().toString(36).slice(2, 8);
  }

  function append(kind, fields) {
    const t = Date.now();
    const e = { id: newId(t), t, kind, ...fields };
    const list = load();
    list.push(e);
    save(list);
    return e;
  }

  function all(filter) {
    const list = load();
    return filter ? list.filter(filter) : list.slice();
  }

  function exportJSON() {
    return JSON.stringify({ format: KEY, exported: Date.now(), events: load() }, null, 1);
  }

  // Merge an export into this log: events are deduplicated by id and kept in time
  // order, so importing the same file twice changes nothing.
  function importJSON(text) {
    const data = JSON.parse(text);
    const incoming = Array.isArray(data) ? data : data.events;
    if (!Array.isArray(incoming)) {
      throw new Error('not an event export');
    }
    const list = load();
    const have = new Set(list.map((e) => e.id));
    let added = 0;
    for (const e of incoming) {
      if (e && e.id && e.kind && typeof e.t === 'number' && !have.has(e.id)) {
        list.push(e);
        have.add(e.id);
        added++;
      }
    }
    list.sort((a, b) => a.t - b.t);
    save(list);
    return added;
  }

  // The latest mark per item: {item → status}. A null status clears it. `scope` is a set
  // name, a predicate over the event (srs/plan.js wordScope), or nothing (every set).
  function marks(scope) {
    const out = {};
    const keep = typeof scope === 'function' ? scope : (e) => !scope || e.set === scope;
    for (const e of load()) {
      if (e.kind === 'mark' && keep(e)) {
        if (e.status) {
          out[e.item] = e.status;
        } else {
          delete out[e.item];
        }
      }
    }
    return out;
  }

  window.LPEvents = {
    append, all, exportJSON, importJSON, marks,
    get persistent() {
      load();
      return !memory;
    },
  };
})();
