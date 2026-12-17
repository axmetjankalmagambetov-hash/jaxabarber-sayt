/**
 * Photo field for the admin forms (stage 7 A3). The phone's picture is shrunk in the browser first (longest side
 * 2400 px, JPEG 0.9: keeps the upload under the server's 4 MB), then sent as the raw body to POST /api/admin/media.
 * The server re-encodes it (no EXIF) and answers {key, url480, url1600}; the form stores url1600.
 * Layout = the owner's variant B: a small square preview with the buttons beside it.
 */
import { h } from '../account.js';

const MAX_SIDE = 2400;
const TYPES = ['image/jpeg', 'image/png', 'image/webp'];

async function shrink(file) {
  const bmp = await createImageBitmap(file, { imageOrientation: 'from-image' });
  const k = Math.min(1, MAX_SIDE / Math.max(bmp.width, bmp.height));
  const canvas = document.createElement('canvas');
  canvas.width = Math.round(bmp.width * k);
  canvas.height = Math.round(bmp.height * k);
  const ctx = canvas.getContext('2d');
  ctx.fillStyle = '#fff'; // a transparent PNG becomes white, not black
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  ctx.drawImage(bmp, 0, 0, canvas.width, canvas.height);
  bmp.close();
  return new Promise((resolve) => canvas.toBlob(resolve, 'image/jpeg', 0.9));
}

async function upload(blob) {
  try {
    const r = await fetch('/api/admin/media', {
      method: 'POST', body: blob, headers: { 'Content-Type': 'image/jpeg' }, credentials: 'same-origin',
    });
    let data = null;
    try { data = await r.json(); } catch { /* not JSON */ }
    return { ok: r.ok, status: r.status, data };
  } catch {
    return { ok: false, status: 0, data: null };
  }
}

/** One picked file -> {url} (the stored 1600 px link) or {code} (an error key of CAT[lang].photo.err). */
export async function uploadPicked(f) {
  if (!TYPES.includes(f.type) && !/\.(heic|heif)$/i.test(f.name)) return { code: 'type' };
  let blob = null;
  try { blob = await shrink(f); } catch { blob = null; }
  if (!blob) return { code: 'type' };
  const r = await upload(blob);
  if (r.ok && r.data && r.data.url1600) return { url: r.data.url1600 };
  return { code: r.status === 0 ? 'net' : (r.data && (r.data.fields ? r.data.fields.file : r.data.error)) || 'net' };
}

/** A stored image path ('./assets/…' from the old catalog, or an https bucket link) as seen from /admin/. */
export function shown(url) {
  if (!url) return '';
  return /^https:\/\//.test(url) ? url : `../${url.replace(/^\.\//, '').replace(/^\//, '')}`;
}

/** opts: { url, texts (CAT[lang].photo), onChange(url|null), toast(msg, bad) } -> element */
export function photoField(opts) {
  const x = opts.texts;
  let url = opts.url || null;
  let busy = false;
  const file = h('input', { type: 'file', accept: TYPES.join(','), class: 'sr-only', tabindex: '-1', 'aria-hidden': 'true' });
  const box = h('div', { class: 'photo' });

  function paint() {
    const img = url ? h('img', { src: shown(url), alt: '', loading: 'lazy', decoding: 'async' })
      : h('span', { class: 'photo-empty', text: x.none });
    const frame = h('div', { class: `photo-frame${busy ? ' busy' : ''}` }, img, busy ? h('span', { class: 'photo-busy', text: x.uploading }) : null);
    const pick = h('button', { type: 'button', class: 'btn', disabled: busy, text: url ? x.change : x.pick, onclick: () => file.click() });
    const drop = url ? h('button', { type: 'button', class: 'btn btn-ghost', disabled: busy, text: x.remove,
      onclick: () => { url = null; opts.onChange(null); paint(); } }) : null;
    box.replaceChildren(frame, h('div', { class: 'photo-actions' }, pick, drop), file);
  }

  file.addEventListener('change', async () => {
    const f = file.files && file.files[0];
    file.value = '';
    if (!f) return;
    busy = true; paint();
    const r = await uploadPicked(f);
    busy = false;
    if (r.url) { url = r.url; opts.onChange(url); paint(); return; }
    paint();
    opts.toast(x.err[r.code] || x.err.net, true);
  });

  paint();
  return box;
}
