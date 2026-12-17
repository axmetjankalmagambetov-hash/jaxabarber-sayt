/**
 * Product modal media (stage 7 A3): the 360° spin made in the admin, and extra photos.
 * A product with neither keeps the old three.js viewer (product-3d.js) until the owner decides about it.
 * Spin: 36 WebP frames (600 px on phones, 1000 px on big screens), drag/swipe with inertia, arrow keys, a short
 * auto-turn hint unless prefers-reduced-motion. Variants for the owner's pick: ?mv=a (tabs) | ?mv=b (thumbnail strip).
 */

const REDUCED = typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;

function el(tag, attrs = {}, ...kids) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v === null || v === undefined || v === false) continue;
    if (k === 'text') n.textContent = v;
    else if (k.startsWith('on')) n.addEventListener(k.slice(2), v);
    else n.setAttribute(k, v === true ? '' : String(v));
  }
  for (const k of kids) if (k) n.append(k);
  return n;
}

/** The spin viewer inside host. Returns { destroy() }. */
export function spinViewer(host, spin, label, hint) {
  const size = Math.min(window.innerWidth, 1200) * (window.devicePixelRatio || 1) > 900 ? 1000 : 600;
  const count = spin.count;
  const frames = new Array(count);
  const img = el('img', { class: 'spin-img', alt: label, draggable: 'false', decoding: 'async',
    src: `${spin.base}/${size}/00.webp` });
  const box = el('div', { class: 'spin', tabindex: '0', role: 'img', 'aria-label': label }, img,
    el('span', { class: 'spin-badge', 'aria-hidden': 'true', text: '360°' }), hint ? el('span', { class: 'spin-hint', text: hint }) : null);
  host.replaceChildren(box);

  let cur = 0;
  let pos = 0; // fractional frame
  let vel = 0;
  let raf = 0;
  let alive = true;
  const show = (n) => {
    const k = ((Math.round(n) % count) + count) % count;
    if (k === cur) return;
    cur = k;
    img.src = `${spin.base}/${size}/${String(k).padStart(2, '0')}.webp`;
  };
  // warm the cache: every frame once (small WebP, ~1-1.5 MB in all at 600 px)
  for (let i = 0; i < count; i += 1) { frames[i] = new Image(); frames[i].decoding = 'async'; frames[i].src = `${spin.base}/${size}/${String(i).padStart(2, '0')}.webp`; }

  const perPx = () => count / Math.max(240, box.clientWidth * 1.2);
  let lastX = null; let lastT = 0;
  box.addEventListener('pointerdown', (e) => {
    lastX = e.clientX; lastT = performance.now(); vel = 0; cancelAnimationFrame(raf);
    box.setPointerCapture(e.pointerId); box.classList.add('is-dragging'); stopHint();
  });
  box.addEventListener('pointermove', (e) => {
    if (lastX === null) return;
    const now = performance.now();
    const d = (e.clientX - lastX) * perPx();
    vel = d / Math.max(8, now - lastT);
    pos -= d; lastX = e.clientX; lastT = now;
    show(pos);
  });
  const end = () => {
    if (lastX === null) return;
    lastX = null; box.classList.remove('is-dragging');
    if (REDUCED) return;
    let v = -vel * 16;
    const glide = () => {
      if (!alive || Math.abs(v) < 0.02) return;
      pos += v; v *= 0.92; show(pos);
      raf = requestAnimationFrame(glide);
    };
    raf = requestAnimationFrame(glide);
  };
  box.addEventListener('pointerup', end);
  box.addEventListener('pointercancel', end);
  box.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowLeft') { pos -= 1; show(pos); e.preventDefault(); stopHint(); }
    if (e.key === 'ArrowRight') { pos += 1; show(pos); e.preventDefault(); stopHint(); }
  });

  // auto-turn hint: one slow half turn when it opens
  let hintTimer = 0;
  function stopHint() { clearInterval(hintTimer); hintTimer = 0; box.classList.add('is-touched'); }
  if (!REDUCED) {
    let steps = 0;
    hintTimer = setInterval(() => { pos += 1; show(pos); steps += 1; if (steps >= count / 2) { clearInterval(hintTimer); hintTimer = 0; } }, 70);
  }

  return {
    destroy() { alive = false; cancelAnimationFrame(raf); clearInterval(hintTimer); },
  };
}

/** Photos as a swipe row with dots. Returns { destroy() }. */
export function photoRow(host, urls, label) {
  const track = el('div', { class: 'pgal-track' }, ...urls.map((u, i) => el('img', {
    src: u, alt: `${label} ${i + 1}/${urls.length}`, loading: i ? 'lazy' : 'eager', decoding: 'async', draggable: 'false' })));
  const dots = urls.length > 1 ? el('div', { class: 'pgal-dots', 'aria-hidden': 'true' }, ...urls.map((_, i) => el('i', { class: i ? '' : 'on' }))) : null;
  track.addEventListener('scroll', () => {
    if (!dots) return;
    const k = Math.round(track.scrollLeft / Math.max(1, track.clientWidth));
    [...dots.children].forEach((d, i) => d.classList.toggle('on', i === k));
  }, { passive: true });
  host.replaceChildren(el('div', { class: 'pgal' }, track, dots));
  return { destroy() {} };
}

/**
 * Fill the modal stage for p, or return null when p has neither spin nor extra photos (3D viewer keeps working).
 * label: the product name in the current language; texts: { spin, photos, hint }; resolve(url): the site's path helper.
 */
export function productMediaView(stage, p, label, texts, resolve) {
  const photos = [p.image, ...(p.gallery || [])].filter(Boolean).map(resolve);
  const hasSpin = Boolean(p.spin && p.spin.base);
  if (!hasSpin && !(p.gallery && p.gallery.length)) return null;
  const variant = new URLSearchParams(location.search).get('mv') === 'b' ? 'b' : 'a';
  const view = el('div', { class: 'pmv-view' });
  let current = null;
  const open = (what) => {
    if (current) current.destroy();
    current = what === 'spin' ? spinViewer(view, p.spin, label, texts.hint) : photoRow(view, what === 'photos' ? photos : [what], label);
  };
  let controls = null;
  if (variant === 'a') {
    if (hasSpin && photos.length) {
      const tabs = [['spin', texts.spin], ['photos', `${texts.photos} (${photos.length})`]].map(([k, t], i) => el('button', {
        type: 'button', class: `pmv-tab${i ? '' : ' is-active'}`, 'aria-pressed': String(!i), text: t,
        onclick: (e) => { controls.querySelectorAll('.pmv-tab').forEach((b) => { b.classList.toggle('is-active', b === e.currentTarget); b.setAttribute('aria-pressed', String(b === e.currentTarget)); }); open(k); },
      }));
      controls = el('div', { class: 'pmv-tabs', role: 'group' }, ...tabs);
    }
    open(hasSpin ? 'spin' : 'photos');
  } else {
    const items = [...(hasSpin ? [['spin', `${p.spin.base}/600/00.webp`]] : []), ...photos.map((u) => [u, u])];
    controls = el('div', { class: 'pmv-thumbs', role: 'group' }, ...items.map(([k, src], i) => el('button', {
      type: 'button', class: `pmv-thumb${i ? '' : ' is-active'}`, 'aria-pressed': String(!i),
      'aria-label': k === 'spin' ? texts.spin : `${texts.photos} ${hasSpin ? i : i + 1}`,
      onclick: (e) => { controls.querySelectorAll('.pmv-thumb').forEach((b) => { b.classList.toggle('is-active', b === e.currentTarget); b.setAttribute('aria-pressed', String(b === e.currentTarget)); }); open(k); },
    }, el('img', { src, alt: '', loading: 'lazy' }), k === 'spin' ? el('span', { text: '360°' }) : null)));
    open(hasSpin ? 'spin' : photos[0]);
  }
  stage.replaceChildren(el('div', { class: `pmv pmv-${variant}` }, view, controls));
  return { destroy() { if (current) current.destroy(); } };
}
