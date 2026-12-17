/**
 * Photo field for the admin forms (stage 7 A3). The phone's picture is shrunk in the browser first (longest side
 * 2400 px, JPEG 0.9: keeps the upload under the server's 4 MB), then sent as the raw body to POST /api/admin/media.
 * The server re-encodes it (no EXIF) and answers {key, url480, url1600}; the form stores url1600.
 * Variants for the owner's pick: ?v=a (big preview) | ?v=b (small thumbnail beside the buttons).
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

/** A stored image path ('./assets/…' from the old catalog, or an https bucket link) as seen from /admin/. */
function shown(url) {
  if (!url) return '';
  return /^https:\/\//.test(url) ? url : `../${url.replace(/^\.\//, '').replace(/^\//, '')}`;
}

/** opts: { url, texts (CAT[lang].photo), onChange(url|null), toast(msg, bad) } -> element */
export function photoField(opts) {
  const x = opts.texts;
  const variant = new URLSearchParams(location.search).get('v') === 'b' ? 'b' : 'a';
  let url = opts.url || null;
  let busy = false;
  const file = h('input', { type: 'file', accept: TYPES.join(','), class: 'sr-only', tabindex: '-1', 'aria-hidden': 'true' });
  const box = h('div', { class: `photo photo-${variant}` });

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
    if (!TYPES.includes(f.type) && !/\.(heic|heif)$/i.test(f.name)) { opts.toast(x.err.type, true); return; }
    busy = true; paint();
    let blob = null;
    try { blob = await shrink(f); } catch { blob = null; }
    const r = blob ? await upload(blob) : { ok: false, status: 422, data: { fields: { file: 'type' } } };
    busy = false;
    if (r.ok && r.data && r.data.url1600) { url = r.data.url1600; opts.onChange(url); paint(); return; }
    paint();
    const code = r.status === 0 ? 'net' : (r.data && (r.data.fields ? r.data.fields.file : r.data.error)) || 'net';
    opts.toast(x.err[code] || x.err.net, true);
  });

  paint();
  return box;
}
