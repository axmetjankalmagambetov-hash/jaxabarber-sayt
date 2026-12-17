/**
 * Product extras in the admin product sheet (stage 7 A3): up to 4 more photos and the 360° spin.
 * The spin is made here from a short phone video: the video stays on the phone; the admin marks one full turn with two
 * sliders, 36 frames are cut over that range (centre square, 1000 px WebP), previewed with a finger drag, then sent.
 */
import { h, requestJson } from '../account.js';
import { shown, uploadPicked } from './photo.js';

const FRAMES = 36;
const SIDE = 1000;
const MAX_FRAME = 300 * 1024;
const MAX_GALLERY = 4;

const api = {
  get: (pid) => requestJson('GET', `/api/admin/products/${pid}/media`),
  gallery: (pid, photos) => requestJson('PUT', `/api/admin/products/${pid}/gallery`, { photos }),
  spin: (pid, frames) => requestJson('POST', `/api/admin/products/${pid}/spin`, { frames }),
  noSpin: (pid) => requestJson('DELETE', `/api/admin/products/${pid}/spin`, {}),
};

function blobToB64(blob) {
  return new Promise((resolve, reject) => {
    const r = new FileReader();
    r.onload = () => { const s = String(r.result || ''); resolve(s.slice(s.indexOf(',') + 1)); };
    r.onerror = reject;
    r.readAsDataURL(blob);
  });
}
function toBlob(canvas, q) { return new Promise((resolve) => canvas.toBlob(resolve, 'image/webp', q)); }
function seek(video, t) {
  return new Promise((resolve) => {
    const done = () => { video.removeEventListener('seeked', done); resolve(); };
    video.addEventListener('seeked', done);
    video.currentTime = Math.min(Math.max(t, 0), Math.max(0, video.duration - 0.01));
  });
}

/**
 * Find one full turn: sample the video (about 8 per second, small grey centre squares), compare each sample with the
 * first one and take the best match after the first quarter of the video. Returns the end time in seconds, or null
 * when no sample looks like the start again (then the admin marks it with the sliders).
 */
async function findTurn(video, onStep) {
  const D = video.duration;
  if (!Number.isFinite(D) || D < 1) return null;
  const n = Math.min(160, Math.max(24, Math.round(D * 8)));
  const S = 32;
  const c = document.createElement('canvas'); c.width = S; c.height = S;
  const ctx = c.getContext('2d', { willReadFrequently: true });
  const grab = () => {
    const s = Math.min(video.videoWidth, video.videoHeight);
    ctx.drawImage(video, (video.videoWidth - s) / 2, (video.videoHeight - s) / 2, s, s, 0, 0, S, S);
    const d = ctx.getImageData(0, 0, S, S).data;
    const g = new Float32Array(S * S);
    for (let i = 0; i < g.length; i += 1) g[i] = d[i * 4] * 0.3 + d[i * 4 + 1] * 0.59 + d[i * 4 + 2] * 0.11;
    return g;
  };
  const diff = (a, b) => { let t = 0; for (let i = 0; i < a.length; i += 1) t += Math.abs(a[i] - b[i]); return t / a.length; };
  await seek(video, 0);
  const first = grab();
  const ds = [];
  for (let i = 1; i <= n; i += 1) {
    const t = (D * i) / n;
    await seek(video, t);
    ds.push({ t, d: diff(first, grab()) });
    if (onStep) onStep(i, n);
  }
  const top = Math.max(...ds.map((x) => x.d));
  if (!(top > 2)) return null; // nothing moves in the video
  const late = ds.filter((x) => x.t >= D * 0.25);
  const best = late.reduce((a, b) => (b.d < a.d ? b : a), late[0]);
  // the start must really come back: much closer than the most different moment
  if (!best || best.d > top * 0.35) return null;
  // the first good match is one turn (a video of two turns has two dips)
  const firstDip = late.find((x) => x.d <= best.d + top * 0.08);
  return firstDip ? firstDip.t : best.t;
}

/** opts: { pid, texts (CAT[lang].media), photoTexts (CAT[lang].photo), toast(msg, bad), icon(name) } -> element */
export function productMedia(opts) {
  const x = opts.texts;
  const st = { gallery: [], spin: null, busy: false };
  const box = h('div', { class: 'pm' }, h('p', { class: 'muted', text: '…' }));
  const file = h('input', { type: 'file', accept: 'image/jpeg,image/png,image/webp', class: 'sr-only', tabindex: '-1', 'aria-hidden': 'true' });
  const vfile = h('input', { type: 'file', accept: 'video/*', class: 'sr-only', tabindex: '-1', 'aria-hidden': 'true' });

  async function load() {
    const r = await api.get(opts.pid);
    if (r.ok && r.data) { st.gallery = r.data.gallery; st.spin = r.data.spin; }
    paint();
  }

  async function saveGallery(next) {
    st.busy = true; paint();
    const r = await api.gallery(opts.pid, next);
    st.busy = false;
    if (r.ok && r.data) { st.gallery = r.data.gallery; opts.toast(x.saved); } else opts.toast(x.err.net, true);
    paint();
  }

  file.addEventListener('change', async () => {
    const f = file.files && file.files[0];
    file.value = '';
    if (!f) return;
    st.busy = true; paint();
    const r = await uploadPicked(f);
    st.busy = false;
    if (!r.url) { paint(); opts.toast(opts.photoTexts.err[r.code] || opts.photoTexts.err.net, true); return; }
    await saveGallery([...st.gallery, r.url]);
  });
  vfile.addEventListener('change', () => {
    const f = vfile.files && vfile.files[0];
    vfile.value = '';
    if (f) openMaker(f);
  });

  function paint() {
    const thumbs = st.gallery.map((u, i) => h('div', { class: 'pm-thumb' },
      h('img', { src: shown(u), alt: '', loading: 'lazy' }),
      h('button', { type: 'button', class: 'pm-x', 'aria-label': x.removePhoto, disabled: st.busy,
        onclick: () => saveGallery(st.gallery.filter((_, j) => j !== i)) }, '×')));
    const add = st.gallery.length < MAX_GALLERY ? h('button', { type: 'button', class: 'pm-add', disabled: st.busy,
      onclick: () => file.click() }, h('span', { text: '+' }), h('small', { text: x.addPhoto })) : null;
    const spinLine = st.spin
      ? h('div', { class: 'pm-spin' }, h('img', { src: `${st.spin.base}/600/00.webp`, alt: '' }),
        h('div', {}, h('b', { text: x.spinOn }), h('div', { class: 'pm-btns' },
          h('button', { type: 'button', class: 'btn', disabled: st.busy, text: x.spinRedo, onclick: () => vfile.click() }),
          h('button', { type: 'button', class: 'btn btn-ghost', disabled: st.busy, text: x.remove, onclick: removeSpin }))))
      : h('div', { class: 'pm-spin' }, h('div', {}, h('span', { class: 'muted', text: x.spinOff }),
        h('div', { class: 'pm-btns' }, h('button', { type: 'button', class: 'btn', disabled: st.busy, text: x.fromVideo, onclick: () => vfile.click() }))));
    box.replaceChildren(
      h('span', { class: 'f-label', text: `${x.gallery} (${st.gallery.length}/${MAX_GALLERY})` }),
      h('div', { class: 'pm-grid' }, ...thumbs, add),
      h('span', { class: 'f-label pm-gap', text: x.spin }), spinLine, h('p', { class: 'f-hint', text: x.spinHint }), file, vfile);
  }

  async function removeSpin() {
    if (!window.confirm(x.spinRemoveAsk)) return;
    st.busy = true; paint();
    const r = await api.noSpin(opts.pid);
    st.busy = false;
    if (r.ok && r.data) st.spin = r.data.spin; else opts.toast(x.err.net, true);
    paint();
  }

  /* ---------- video -> 36 frames ---------- */
  function openMaker(f) {
    const src = URL.createObjectURL(f);
    const video = h('video', { src, muted: true, playsinline: true, preload: 'auto', class: 'mk-video' });
    video.muted = true;
    const from = h('input', { type: 'range', min: '0', max: '1000', value: '0', 'aria-label': x.start });
    const to = h('input', { type: 'range', min: '0', max: '1000', value: '1000', 'aria-label': x.end });
    const fromT = h('span', { class: 'mono' });
    const toT = h('span', { class: 'mono' });
    const status = h('p', { class: 'muted', 'aria-live': 'polite' });
    const canvas = h('canvas', { class: 'mk-preview', width: String(SIDE), height: String(SIDE), hidden: true, 'aria-label': x.preview });
    const cutBtn = h('button', { type: 'button', class: 'btn btn-ice btn-full', text: x.cut });
    const saveBtn = h('button', { type: 'button', class: 'btn btn-ice btn-full', text: x.save, hidden: true });
    let blobs = [];
    let bitmaps = [];
    const sec = (v) => (video.duration || 0) * (Number(v) / 1000);
    const fmt = (t) => `${t.toFixed(1)} s`;
    function labels() {
      if (Number(from.value) > Number(to.value) - 20) from.value = String(Math.max(0, Number(to.value) - 20));
      fromT.textContent = fmt(sec(from.value)); toT.textContent = fmt(sec(to.value));
    }
    from.addEventListener('input', () => { labels(); seek(video, sec(from.value)); });
    to.addEventListener('input', () => { labels(); seek(video, sec(to.value)); });
    video.addEventListener('loadedmetadata', labels);
    video.addEventListener('loadeddata', async () => {
      cutBtn.disabled = true; from.disabled = true; to.disabled = true;
      let end = null;
      try {
        end = await findTurn(video, (i, n) => { status.textContent = x.finding.replace('{p}', String(Math.round((i / n) * 100))); });
      } catch { end = null; }
      if (end) {
        to.value = String(Math.round((end / video.duration) * 1000));
        status.textContent = x.found.replace('{s}', end.toFixed(1));
      } else {
        status.textContent = x.notFound;
      }
      labels();
      await seek(video, 0);
      cutBtn.disabled = false; from.disabled = false; to.disabled = false;
    }, { once: true });
    video.addEventListener('error', () => { status.textContent = x.err.video; cutBtn.disabled = true; });

    async function cut() {
      cutBtn.disabled = true; from.disabled = true; to.disabled = true;
      const work = h('canvas', { width: String(SIDE), height: String(SIDE) });
      const ctx = work.getContext('2d');
      blobs = []; bitmaps.forEach((b) => b.close()); bitmaps = [];
      const a = sec(from.value); const b = sec(to.value);
      try {
        for (let i = 0; i < FRAMES; i += 1) {
          status.textContent = x.cutting.replace('{n}', String(i + 1));
          await seek(video, a + ((b - a) * i) / FRAMES); // one full turn: the last frame stops just before the start again
          const s = Math.min(video.videoWidth, video.videoHeight);
          ctx.drawImage(video, (video.videoWidth - s) / 2, (video.videoHeight - s) / 2, s, s, 0, 0, SIDE, SIDE);
          let blob = await toBlob(work, 0.85);
          if (blob && blob.size > MAX_FRAME) blob = await toBlob(work, 0.7);
          if (!blob || blob.size > MAX_FRAME) throw new Error('big');
          blobs.push(blob);
          bitmaps.push(await createImageBitmap(work));
        }
      } catch {
        status.textContent = x.err.video;
        cutBtn.disabled = false; from.disabled = false; to.disabled = false;
        return;
      }
      status.textContent = x.preview;
      video.hidden = true; canvas.hidden = false; saveBtn.hidden = false;
      cutBtn.textContent = x.again; cutBtn.className = 'btn btn-full'; cutBtn.disabled = false;
      from.disabled = false; to.disabled = false;
      draw(0);
    }
    let shownFrame = 0;
    function draw(n) {
      shownFrame = ((n % FRAMES) + FRAMES) % FRAMES;
      const b = bitmaps[shownFrame];
      if (b) canvas.getContext('2d').drawImage(b, 0, 0, SIDE, SIDE);
    }
    let dragX = null; let dragFrame = 0;
    canvas.addEventListener('pointerdown', (e) => { dragX = e.clientX; dragFrame = shownFrame; canvas.setPointerCapture(e.pointerId); });
    canvas.addEventListener('pointermove', (e) => {
      if (dragX === null) return;
      draw(dragFrame + Math.round((e.clientX - dragX) / (canvas.clientWidth / FRAMES)));
    });
    canvas.addEventListener('pointerup', () => { dragX = null; });
    canvas.addEventListener('pointercancel', () => { dragX = null; });
    cutBtn.addEventListener('click', () => {
      if (!canvas.hidden) { canvas.hidden = true; video.hidden = false; saveBtn.hidden = true; cutBtn.textContent = x.cut; cutBtn.className = 'btn btn-ice btn-full'; return; }
      cut();
    });
    saveBtn.addEventListener('click', async () => {
      saveBtn.disabled = true; cutBtn.disabled = true;
      status.textContent = x.saving;
      let frames;
      try { frames = await Promise.all(blobs.map(blobToB64)); } catch { frames = null; }
      const r = frames ? await api.spin(opts.pid, frames) : { ok: false, status: 0, data: null };
      if (r.ok && r.data) { st.spin = r.data.spin; opts.toast(x.saved); close(); paint(); return; }
      saveBtn.disabled = false; cutBtn.disabled = false;
      const code = r.data && (r.data.fields ? 'video' : r.data.error);
      status.textContent = (opts.photoTexts.err[code] || x.err[code] || x.err.net);
    });

    const sheet = h('div', { class: 'sheet mk', role: 'dialog', 'aria-modal': 'true', 'aria-label': x.spin },
      h('div', { class: 'grab' }),
      h('div', { class: 'sheet-head' }, h('strong', { class: 'sheet-title', text: x.spin }),
        h('button', { type: 'button', class: 'icon-btn', 'aria-label': x.close, onclick: () => close() }, opts.icon('close'))),
      h('p', { class: 'f-hint', text: x.makerHint }),
      h('div', { class: 'mk-stage' }, video, canvas),
      h('label', { class: 'field' }, h('span', { class: 'f-label' }, x.start, ' ', fromT), from),
      h('label', { class: 'field' }, h('span', { class: 'f-label' }, x.end, ' ', toT), to),
      status, h('div', { class: 'actions' }, cutBtn, saveBtn));
    const bg = h('div', { class: 'sheet-bg mk-bg', onclick: (e) => { if (e.target === bg) close(); } }, sheet);
    function close() {
      bitmaps.forEach((b) => b.close()); bitmaps = []; blobs = [];
      URL.revokeObjectURL(src);
      bg.remove();
    }
    document.body.append(bg);
  }

  load();
  return box;
}
