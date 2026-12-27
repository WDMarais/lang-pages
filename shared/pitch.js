// Pitch contours for the A/B overlay: the reference clip and your take, drawn on one chart.
//
// analyse(src) decodes a clip (a URL or a Blob) and tracks its pitch every 10 ms with
// pitchy's McLeod pitch method (shared/vendor/pitchy-4.1.0.min.js). It keeps frames that
// are loud enough and clearly pitched, and expresses pitch in semitones from the
// speaker's own median, so a deep voice and a high one compare by shape alone. The speech
// span (first to last loud frame) is what gets drawn: draw() stretches both spans to the
// same width, which lines up a word's syllables well enough; sentences drift (DTW later).
//
// No score: the chart is for seeing where a tone's shape differs.
// Board: lang-pages/ab-pitch-overlay.

(function () {
  const HOP = 0.01; // seconds between frames
  const MIN_HZ = 60;
  const MAX_HZ = 500;
  const CLARITY = 0.8;
  const QUIET = 0.08; // a frame under this share of the clip's loud level is silence

  let actx = null;
  const audioCtx = () => actx || (actx = new (window.AudioContext || window.webkitAudioContext)());

  async function decode(src) {
    const bytes = src instanceof Blob ? await src.arrayBuffer() : await (await fetch(src)).arrayBuffer();
    return audioCtx().decodeAudioData(bytes);
  }

  function median(xs) {
    const s = Array.from(xs).sort((a, b) => a - b);
    return s.length ? s[s.length >> 1] : NaN;
  }

  // {st: Float32Array (semitones from the median, NaN where unvoiced), t0, t1 (the speech
  //  span in seconds), start, end (its frame range), hz (the median), dur}
  // 4th-order Butterworth high-pass (two biquads, RBJ cookbook). A breath pop on the mic is
  // a 5-30 Hz thump that can clip and swamp both the pitch detector and the loudness, while
  // the lowest voice here is 60 Hz.
  function highpass(x, sr, fc) {
    let y = x;
    for (const q of [0.5412, 1.3066]) {
      const w = (2 * Math.PI * fc) / sr;
      const a = Math.sin(w) / (2 * q);
      const cw = Math.cos(w);
      const a0 = 1 + a;
      const b0 = (1 + cw) / 2 / a0, b1 = -(1 + cw) / a0, b2 = b0;
      const a1 = (-2 * cw) / a0, a2 = (1 - a) / a0;
      const out = new Float32Array(y.length);
      let x1 = 0, x2 = 0, y1 = 0, y2 = 0;
      for (let i = 0; i < y.length; i++) {
        const v = b0 * y[i] + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2;
        x2 = x1; x1 = y[i]; y2 = y1; y1 = v;
        out[i] = v;
      }
      y = out;
    }
    return y;
  }

  function track(ab) {
    const sr = ab.sampleRate;
    const x = highpass(ab.getChannelData(0), sr, 55);
    const win = sr > 24000 ? 2048 : 1024;
    const hop = Math.round(HOP * sr);
    const n = Math.max(0, Math.floor((x.length - win) / hop) + 1);
    const det = window.Pitchy.PitchDetector.forFloat32Array(win);
    const hz = new Float32Array(n);
    const rms = new Float32Array(n);
    for (let i = 0; i < n; i++) {
      const f = x.subarray(i * hop, i * hop + win);
      let s = 0;
      for (let j = 0; j < f.length; j++) {
        s += f[j] * f[j];
      }
      rms[i] = Math.sqrt(s / f.length);
      const [p, c] = det.findPitch(f, sr);
      hz[i] = c >= CLARITY && p >= MIN_HZ && p <= MAX_HZ ? p : 0;
    }
    // "Loud" is the 95th percentile, not the maximum: a connection pop or a bump on the mic
    // is one short spike and would otherwise make the whole take look like silence.
    const sorted = Array.from(rms).sort((a, b) => a - b);
    const loud = sorted.length ? sorted[Math.floor(sorted.length * 0.95)] : 0;
    // ...and silence must also stand clear of the take's own background hiss (its quietest
    // fifth), which on some mics sits near QUIET of the speech.
    const floor = sorted.length ? sorted[Math.floor(sorted.length * 0.2)] : 0;
    const thr = Math.max(loud * QUIET, floor * 3);
    let start = 0;
    let end = n - 1;
    while (start < n && rms[start] < thr) {
      start++;
    }
    while (end > start && rms[end] < thr) {
      end--;
    }
    const voiced = [];
    for (let i = start; i <= end; i++) {
      if (hz[i] && rms[i] >= thr) {
        voiced.push(hz[i]);
      } else {
        hz[i] = 0;
      }
    }
    const mid = median(voiced);
    const raw = new Float32Array(n).fill(NaN);
    for (let i = start; i <= end; i++) {
      if (hz[i]) {
        let st = 12 * Math.log2(hz[i] / mid);
        if (Math.abs(Math.abs(st) - 12) < 3) {
          st -= 12 * Math.sign(st); // an octave slip, not a real leap
        }
        raw[i] = Math.abs(st) <= 15 ? st : NaN;
      }
    }
    // Median of 5 over voiced neighbours smooths jitter; lone voiced frames are dropped.
    const st = new Float32Array(n).fill(NaN);
    for (let i = start; i <= end; i++) {
      if (Number.isNaN(raw[i])) {
        continue;
      }
      const near = [];
      for (let j = i - 2; j <= i + 2; j++) {
        if (j >= 0 && j < n && !Number.isNaN(raw[j])) {
          near.push(raw[j]);
        }
      }
      if (near.length >= 3) {
        st[i] = median(near);
      }
    }
    const centre = win / 2 / sr;
    return { st, start, end, t0: start * HOP + centre, t1: end * HOP + centre, hz: mid, dur: ab.duration };
  }

  const analyse = async (src) => track(await decode(src));

  // Draw ref (blue) and mine (red) on canvas. opts: {labels: [{text, tone}], head: {which:
  // 'ref'|'mine', t: seconds} for the playhead}.
  function draw(canvas, ref, mine, opts) {
    const o = opts || {};
    const dpr = window.devicePixelRatio || 1;
    const w = canvas.clientWidth;
    const h = canvas.clientHeight;
    canvas.width = Math.round(w * dpr);
    canvas.height = Math.round(h * dpr);
    const g = canvas.getContext('2d');
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.clearRect(0, 0, w, h);
    const top = 26;
    const bot = h - 8;
    const padX = 10;
    let lo = -6;
    let hi = 6;
    for (const c of [ref, mine]) {
      if (c) {
        for (let i = c.start; i <= c.end; i++) {
          if (!Number.isNaN(c.st[i])) {
            lo = Math.min(lo, c.st[i]);
            hi = Math.max(hi, c.st[i]);
          }
        }
      }
    }
    lo -= 1;
    hi += 1;
    const y = (st) => bot - ((st - lo) / (hi - lo)) * (bot - top);
    const x = (c, i) => padX + ((i - c.start) / Math.max(1, c.end - c.start)) * (w - 2 * padX);

    g.strokeStyle = 'rgba(0,0,0,0.15)';
    g.lineWidth = 1;
    g.setLineDash([4, 4]);
    g.beginPath();
    g.moveTo(padX, y(0));
    g.lineTo(w - padX, y(0));
    g.stroke();
    g.setLineDash([]);

    const labels = o.labels || [];
    const font = getComputedStyle(canvas).fontFamily || 'sans-serif';
    labels.forEach((l, k) => {
      const x0 = padX + (k / labels.length) * (w - 2 * padX);
      const x1 = padX + ((k + 1) / labels.length) * (w - 2 * padX);
      if (k) {
        g.strokeStyle = 'rgba(0,0,0,0.08)';
        g.beginPath();
        g.moveTo(x0, top - 4);
        g.lineTo(x0, bot);
        g.stroke();
      }
      g.fillStyle = 'rgba(0,0,0,0.55)';
      g.font = `16px ${font}`;
      g.textAlign = 'center';
      g.fillText(l.text, (x0 + x1) / 2, 18);
      if (l.tone) {
        g.font = `11px ${font}`;
        g.fillText(String(l.tone), (x0 + x1) / 2 + 12, 10);
      }
    });

    const line = (c, colour, width) => {
      if (!c) {
        return;
      }
      g.strokeStyle = colour;
      g.lineWidth = width;
      g.lineJoin = 'round';
      g.lineCap = 'round';
      g.beginPath();
      let pen = false;
      for (let i = c.start; i <= c.end; i++) {
        if (Number.isNaN(c.st[i])) {
          pen = false;
          continue;
        }
        if (pen) {
          g.lineTo(x(c, i), y(c.st[i]));
        } else {
          g.moveTo(x(c, i), y(c.st[i]));
          pen = true;
        }
      }
      g.stroke();
    };
    line(ref, '#2563eb', 3.5);
    line(mine, '#dc2626', 2.5);

    const head = o.head;
    const c = head && (head.which === 'ref' ? ref : mine);
    if (c && head.t >= c.t0 && head.t <= c.t1) {
      const hx = padX + ((head.t - c.t0) / Math.max(0.01, c.t1 - c.t0)) * (w - 2 * padX);
      g.strokeStyle = head.which === 'ref' ? '#2563eb' : '#dc2626';
      g.lineWidth = 1.5;
      g.beginPath();
      g.moveTo(hx, top - 4);
      g.lineTo(hx, bot);
      g.stroke();
    }
  }

  // Syllable labels for a chart: the text's hanzi, with tones from a cn/ audio key
  // (cn/yu4ding4) when the counts agree.
  function labels(text, key) {
    const chars = Array.from(text || '').filter((ch) => /\p{Script=Han}/u.test(ch));
    const tones = /^cn\//.test(key || '') ? (key.slice(3).match(/[a-z]+([1-5])/g) || []).map((s) => +s.slice(-1)) : [];
    return chars.map((ch, i) => ({ text: ch, tone: tones.length === chars.length ? tones[i] : 0 }));
  }

  window.LPPitch = { analyse, draw, labels, supported: !!(window.AudioContext || window.webkitAudioContext) };
})();
