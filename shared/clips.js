// The learner's own recordings: read a card aloud, hear it back beside the reference clip.
//
// A take's audio lives in this browser's IndexedDB (db "lp-clips", by clip id); the log
// (shared/events.js) gets a `recording` event {set, face, key, clip, mime, ms}, where `key`
// is the audio key of the reference it shadows (cn/yu4ding4, sent/cn-…). The latest
// recording event for a key is "my take" for it. Signed in, the audio also goes up to
// /api/clips/<clip> (scripts/srs-log-server.py), so another device that synced the event
// fetches the take from there on first play and keeps a copy. A failed upload is retried
// on the next sync. Signed out, takes stay on this device.
//
// Storage: GET /api/clips says how many takes the box holds and how much of the per-user
// quota they use. A take the box refuses as full (507) stays on this device, marked
// not uploaded. `status` holds what's known and a `lp-clips` document event fires when it
// changes; the SRS menu (srs/chrome.js) shows it, and warns at 90% or when full.
//
// Needs MediaRecorder and a secure context (https, or localhost) for the microphone.
// Later (memory diction-shadowing-idea): pitch overlay, ASR scoring.

(function () {
  const L = window.LPEvents;
  const DB = 'lp-clips';
  const STORE = 'clips';
  const API = '/api/clips/';
  const MAX_MS = 30000; // a take stops itself after 30 s

  const supported = !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia && window.MediaRecorder);

  let dbp = null;
  function db() {
    if (!dbp) {
      dbp = new Promise((resolve, reject) => {
        const r = indexedDB.open(DB, 1);
        r.onupgradeneeded = () => r.result.createObjectStore(STORE, { keyPath: 'id' });
        r.onsuccess = () => resolve(r.result);
        r.onerror = () => reject(r.error);
      });
    }
    return dbp;
  }

  async function tx(mode, fn) {
    const d = await db();
    return new Promise((resolve, reject) => {
      const t = d.transaction(STORE, mode);
      const req = fn(t.objectStore(STORE));
      t.oncomplete = () => resolve(req && req.result);
      t.onerror = () => reject(t.error);
    });
  }

  const put = (rec) => tx('readwrite', (s) => s.put(rec));
  const del = (id) => tx('readwrite', (s) => s.delete(id));
  const get = (id) => tx('readonly', (s) => s.get(id));
  const allLocal = () => tx('readonly', (s) => s.getAll());

  const signedIn = () => {
    try {
      return !!localStorage.getItem('lp-sync');
    } catch {
      return false;
    }
  };

  function newId() {
    return Date.now().toString(36) + '-' + Math.random().toString(36).slice(2, 8);
  }

  // Connecting a mic can spike (a pop, a burst of gain) for a moment, so the mic stays open
  // between takes, closed after IDLE_MS without one or when the page is hidden, and a
  // fresh connection waits SETTLE_MS before the take starts so the spike stays out of it
  // (it would also become the "loudest frame" the pitch chart trims silence against).
  // Note: a Bluetooth headset sits in its call profile (tinny playback) while the mic is
  // open; pick another mic in the SRS menu then. The browser's voice processing (echo
  // cancellation, noise suppression, auto gain) is off: it bends the pitch the overlay
  // draws. The chosen mic is localStorage lp-mic (a deviceId).
  const MIC_KEY = 'lp-mic';
  const IDLE_MS = 90000;
  const SETTLE_MS = 300;
  let live = null;
  let liveId = null;
  let idle = null;
  function closeMic() {
    clearTimeout(idle);
    if (live) {
      live.getTracks().forEach((t) => t.stop());
      live = null;
    }
  }
  function micId() {
    try {
      return localStorage.getItem(MIC_KEY) || '';
    } catch {
      return '';
    }
  }
  async function mic() {
    clearTimeout(idle);
    const open = live && live.getAudioTracks().some((t) => t.readyState === 'live');
    if (open && liveId === micId()) {
      return live;
    }
    closeMic();
    const audio = { echoCancellation: false, noiseSuppression: false, autoGainControl: false };
    const id = micId();
    try {
      live = await navigator.mediaDevices.getUserMedia({ audio: id ? { ...audio, deviceId: { exact: id } } : audio });
    } catch (err) {
      if (!id || err.name !== 'OverconstrainedError') {
        throw err;
      }
      live = await navigator.mediaDevices.getUserMedia({ audio }); // that mic is gone: the default
    }
    liveId = id;
    await new Promise((r) => setTimeout(r, SETTLE_MS));
    return live;
  }
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'hidden') {
      closeMic();
    }
  });

  // The microphones the browser offers: [{id, label}]. Labels are blank until the page has
  // been allowed the mic once.
  async function mics() {
    const all = await navigator.mediaDevices.enumerateDevices();
    return all.filter((d) => d.kind === 'audioinput' && d.deviceId !== 'default' && d.deviceId !== 'communications')
      .map((d, i) => ({ id: d.deviceId, label: d.label || `Microphone ${i + 1}` }));
  }
  function setMic(id) {
    try {
      if (id) {
        localStorage.setItem(MIC_KEY, id);
      } else {
        localStorage.removeItem(MIC_KEY);
      }
    } catch {
      // not kept: this page load only uses the default
    }
  }

  // Start recording. Resolves to {stop(): Promise<{blob, mime, ms}>, cancel()} once the mic
  // is open; rejects if it's refused or missing.
  async function record(onAutoStop) {
    const stream = await mic();
    const rec = new MediaRecorder(stream);
    const chunks = [];
    rec.ondataavailable = (e) => e.data.size && chunks.push(e.data);
    const started = Date.now();
    let done = null;
    const finished = new Promise((resolve) => {
      rec.onstop = () => {
        idle = setTimeout(closeMic, IDLE_MS);
        const mime = rec.mimeType || (chunks[0] && chunks[0].type) || 'audio/webm';
        resolve({ blob: new Blob(chunks, { type: mime }), mime, ms: Date.now() - started });
      };
    });
    rec.start();
    const timer = setTimeout(() => {
      if (rec.state === 'recording') {
        rec.stop();
        if (onAutoStop) {
          onAutoStop();
        }
      }
    }, MAX_MS);
    const stop = () => {
      clearTimeout(timer);
      if (rec.state === 'recording') {
        rec.stop();
      }
      done = done || finished;
      return done;
    };
    return { stop, cancel: () => stop().then(() => null) };
  }

  const WARN_AT = 0.9;
  // {takes, pending, server: {count, bytes, quota} | null, full}
  const status = { takes: 0, pending: 0, server: null, full: false };
  const changed = () => document.dispatchEvent(new CustomEvent('lp-clips', { detail: status }));
  const nearFull = () => status.full || !!(status.server && status.server.bytes >= WARN_AT * status.server.quota);

  async function refresh() {
    const gone = deleted();
    status.takes = L.all((e) => e.kind === 'recording' && !gone.has(e.clip)).length;
    status.pending = (await allLocal().catch(() => [])).filter((r) => !r.uploaded).length;
    if (signedIn()) {
      const r = await fetch(API.slice(0, -1), { credentials: 'same-origin' }).catch(() => null);
      if (r && r.ok) {
        status.server = await r.json();
        status.full = status.full && status.server.bytes >= WARN_AT * status.server.quota;
      }
    }
    changed();
    return status;
  }

  async function upload(rec) {
    const r = await fetch(API + encodeURIComponent(rec.id), {
      method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': rec.mime }, body: rec.blob,
    });
    if (r.status === 507) {
      status.full = true;
      changed();
      throw new Error('server storage full');
    }
    if (!r.ok) {
      throw new Error('HTTP ' + r.status);
    }
    rec.uploaded = true;
    await put(rec);
  }

  // Keep a finished take: audio in IndexedDB, a `recording` event in the log, and up to the
  // box when signed in. Returns the event; e.uploaded is a promise of null when the box has
  // it (or there's no box), else the error message (uploadPending() retries on the next sync).
  async function save(fields, take) {
    const id = newId();
    const rec = { id, blob: take.blob, mime: take.mime, uploaded: false };
    await put(rec);
    const e = L.append('recording', { ...fields, clip: id, mime: take.mime, ms: take.ms });
    const up = signedIn() ? upload(rec).then(() => null, (err) => err.message) : Promise.resolve(null);
    up.then(refresh);
    return { ...e, uploaded: up };
  }

  // Clip ids of deleted takes (recording-delete events).
  const deleted = () => new Set(L.all((e) => e.kind === 'recording-delete').map((e) => e.clip));

  // All my takes for an audio key, oldest first, deleted ones left out.
  function takes(key) {
    const gone = deleted();
    return L.all((e) => e.kind === 'recording' && e.key === key && !gone.has(e.clip));
  }

  // Delete a take: a recording-delete event, so every device hides it and the box drops its
  // audio when the event syncs (scripts/srs-log-server.py); this device drops its copy now.
  async function remove(e) {
    L.append('recording-delete', { clip: e.clip, key: e.key });
    await del(e.clip).catch(() => {});
    setTimeout(refresh, 1500); // after the event has gone up
  }
  const count = (key) => takes(key).length;

  // My latest take for an audio key, or null.
  function latest(key) {
    const list = takes(key);
    return list.length ? list[list.length - 1] : null;
  }

  // An object URL for a take: from this device, else fetched from the box and kept.
  async function url(e) {
    let rec = await get(e.clip).catch(() => null);
    if (!rec) {
      const r = await fetch(API + encodeURIComponent(e.clip), { credentials: 'same-origin' });
      if (!r.ok) {
        throw new Error(r.status === 404 ? 'take not on the server' : 'HTTP ' + r.status);
      }
      rec = { id: e.clip, blob: await r.blob(), mime: e.mime, uploaded: true };
      await put(rec);
    }
    return URL.createObjectURL(rec.blob);
  }

  async function uploadPending() {
    if (!signedIn()) {
      return 0;
    }
    const gone = deleted();
    for (const rec of await allLocal()) {
      if (gone.has(rec.id)) {
        await del(rec.id); // deleted on another device
      }
    }
    const pending = (await allLocal()).filter((r) => !r.uploaded);
    try {
      for (const rec of pending) {
        await upload(rec);
      }
    } finally {
      refresh();
    }
    return pending.length;
  }

  if (L.onSync) {
    L.onSync((st) => {
      if (st.state === 'on') {
        uploadPending().catch(() => {});
      } else {
        refresh();
      }
    });
  }

  window.LPClips = { supported, record, save, latest, takes, count, remove, mics, micId, setMic, url, uploadPending, status, refresh, nearFull };
})();
