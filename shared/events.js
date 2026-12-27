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
//   card-note {set, face, label, text}  a quick note on a card, typed mid-review (✎ / n):
//            "redesign as…", "feels like a leech because…"; label is what the card showed
//   recording {set, face, key, clip, mime, ms}  an own-voice take shadowing audio `key`;
//            the audio is in IndexedDB / on the box by clip id (shared/clips.js)
//   recording-delete {clip, key}  that take was deleted: hidden everywhere, audio removed
//   card-note-done {note}  the note with that id was dealt with (/srs/notes.html)
// New kinds may be added; replay ignores kinds it doesn't know.
//
// Storage can be missing or throw (private window, cleared site data); the log then
// lives in memory for the page's lifetime and says so via `LPEvents.persistent`.
//
// Sync (optional): once the learner signs in (/api/login, the owner login on the box, sets
// localStorage "lp-sync"), each new event is also POSTed to /api/events, and sync() merges
// the server's events into this log by id and sends up any the server lacks. A failed
// send is caught by the next sync (page load, tab back in view, back online). Signed out,
// or with the server unreachable, the log is localStorage only, as before.
// scripts/srs-log-server.py is the server side.

(function () {
  const KEY = 'lp-events-v1';
  const SYNC_KEY = 'lp-sync'; // the signed-in user's name, set by /api/login
  const API = '/api/events';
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
    if (syncUser()) {
      send([e]).catch(() => {}); // the next sync() sends it if this fails
    }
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
    return merge(incoming);
  }

  function merge(incoming) {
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

  // Every card note, oldest first, each with `done` (a card-note-done names it).
  function notes() {
    const list = load();
    const done = new Set(list.filter((e) => e.kind === 'card-note-done').map((e) => e.note));
    return list.filter((e) => e.kind === 'card-note').map((e) => ({ ...e, done: done.has(e.id) }));
  }

  // ── Sync with the box ──
  function syncUser() {
    try {
      return localStorage.getItem(SYNC_KEY);
    } catch {
      return null;
    }
  }

  const status = { state: 'off', user: null, at: null, sent: 0, got: 0 };
  const listeners = [];

  function setStatus(fields) {
    Object.assign(status, fields);
    for (const fn of listeners) {
      fn({ ...status });
    }
  }

  async function send(events) {
    const r = await fetch(API, {
      method: 'POST',
      credentials: 'same-origin',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ events }),
    });
    if (!r.ok) {
      throw new Error('HTTP ' + r.status);
    }
    return r.json();
  }

  let running = null;
  // Pull the server's log into this one, then push what the server lacks. Resolves to the
  // number of events pulled in (listeners hear about it with the new status).
  function sync() {
    const user = syncUser();
    if (!user || memory) {
      setStatus({ state: 'off', user: null });
      return Promise.resolve(0);
    }
    if (running) {
      return running;
    }
    running = (async () => {
      try {
        const r = await fetch(API, { credentials: 'same-origin', cache: 'no-store' });
        if (r.status === 401) {
          signOut(); // the login lapsed or was cancelled: back to local only, no re-prompting
          return 0;
        }
        if (!r.ok) {
          throw new Error('HTTP ' + r.status);
        }
        const server = (await r.json()).events || [];
        const got = merge(server);
        const have = new Set(server.map((e) => e.id));
        const mine = load().filter((e) => !have.has(e.id));
        if (mine.length) {
          await send(mine);
        }
        setStatus({ state: 'on', user, at: Date.now(), sent: mine.length, got });
        return got;
      } catch (err) {
        setStatus({ state: 'error', user, error: String(err.message || err) });
        return 0;
      } finally {
        running = null;
      }
    })();
    return running;
  }

  function signOut() {
    try {
      localStorage.removeItem(SYNC_KEY);
    } catch {
      // nothing stored, nothing to clear
    }
    setStatus({ state: 'off', user: null });
  }

  function onSync(fn) {
    listeners.push(fn);
  }

  if (typeof window !== 'undefined' && typeof document !== 'undefined') {
    window.addEventListener('online', () => sync());
    document.addEventListener('visibilitychange', () => {
      if (document.visibilityState === 'visible') {
        sync();
      }
    });
  }

  window.LPEvents = {
    append, all, exportJSON, importJSON, marks, notes, sync, signOut, onSync,
    get syncStatus() {
      return { ...status };
    },
    get persistent() {
      load();
      return !memory;
    },
  };
})();
