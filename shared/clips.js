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

  // Start recording. Resolves to {stop(): Promise<{blob, mime, ms}>, cancel()} once the mic
  // is open; rejects if it's refused or missing.
  async function record(onAutoStop) {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    const rec = new MediaRecorder(stream);
    const chunks = [];
    rec.ondataavailable = (e) => e.data.size && chunks.push(e.data);
    const started = Date.now();
    let done = null;
    const finished = new Promise((resolve) => {
      rec.onstop = () => {
        stream.getTracks().forEach((t) => t.stop());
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

  async function upload(rec) {
    const r = await fetch(API + encodeURIComponent(rec.id), {
      method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': rec.mime }, body: rec.blob,
    });
    if (!r.ok) {
      throw new Error('HTTP ' + r.status);
    }
    rec.uploaded = true;
    await put(rec);
  }

  // Keep a finished take: audio in IndexedDB, a `recording` event in the log, and up to the
  // box when signed in. Returns the event.
  async function save(fields, take) {
    const id = newId();
    const rec = { id, blob: take.blob, mime: take.mime, uploaded: false };
    await put(rec);
    const e = L.append('recording', { ...fields, clip: id, mime: take.mime, ms: take.ms });
    if (signedIn()) {
      upload(rec).catch(() => {}); // uploadPending() retries on the next sync
    }
    return e;
  }

  // My latest take for an audio key, or null.
  function latest(key) {
    const list = L.all((e) => e.kind === 'recording' && e.key === key);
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
    const pending = (await allLocal()).filter((r) => !r.uploaded);
    for (const rec of pending) {
      await upload(rec);
    }
    return pending.length;
  }

  if (L.onSync) {
    L.onSync((st) => {
      if (st.state === 'on') {
        uploadPending().catch(() => {});
      }
    });
  }

  window.LPClips = { supported, record, save, latest, url, uploadPending };
})();
