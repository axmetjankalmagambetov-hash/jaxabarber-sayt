// Checkout helpers with no DOM: cart storage, form validation (same rules as server/jaxa_api/services/requests.py),
// idempotency keys and the POST calls. app.js draws the sheet and calls these.

export const CART_KEY = 'jb_cart_v1';
export const TOKENS_KEY = 'jb_order_tokens';
export const MAX_QTY = 20;
export const MAX_ITEMS = 30;
const NAME_MARKS = " 'ʻʼ’‘-";

/* ---------- Cart storage: [{kind, id, qty}] only (no prices, no names) ---------- */
export function readCart(storage = globalThis.localStorage) {
  try {
    const raw = JSON.parse(storage.getItem(CART_KEY) || '[]');
    if (!Array.isArray(raw)) return [];
    return raw
      .filter((e) => e && (e.kind === 'product' || e.kind === 'bundle') && typeof e.id === 'string')
      .map((e) => ({ kind: e.kind, id: e.id, qty: Math.min(MAX_QTY, Math.max(1, Math.trunc(Number(e.qty)) || 1)) }));
  } catch {
    return [];
  }
}

export function writeCart(entries, storage = globalThis.localStorage) {
  try {
    storage.setItem(CART_KEY, JSON.stringify(entries.map(({ kind, id, qty }) => ({ kind, id, qty }))));
  } catch {
    // storage blocked or full: the cart still works until the page closes
  }
}

/** Entries whose product / bundle is still in the catalog, and the ones dropped. */
export function keepKnown(entries, catalog) {
  const products = new Set(catalog.products.map((p) => p.id));
  const bundles = new Set(catalog.bundles.map((b) => b.id));
  const kept = [];
  const dropped = [];
  for (const e of entries) {
    ((e.kind === 'product' ? products : bundles).has(e.id) ? kept : dropped).push(e);
  }
  return { kept, dropped };
}

/* ---------- Validation (error codes: required, format, length, consent) ---------- */
export function normalizePhone(raw) {
  if (typeof raw !== 'string') return null;
  const s = raw.trim();
  if (!/^\+?[\d\s()-]+$/.test(s)) return null;
  const digits = s.replace(/\D/g, '');
  if (digits.length === 9 && !s.startsWith('+')) return `+998${digits}`;
  if (digits.length === 12 && digits.startsWith('998')) return `+${digits}`;
  return null;
}

function clean(value) {
  return String(value ?? '').normalize('NFC').split(/\s+/).filter(Boolean).join(' ');
}

function isLetter(ch) {
  return /\p{L}/u.test(ch);
}

export function nameError(raw) {
  const name = clean(raw);
  if (!name) return 'required';
  if (name.length < 2 || name.length > 60) return 'length';
  const chars = [...name];
  if (!chars.every((ch) => isLetter(ch) || NAME_MARKS.includes(ch))) return 'format';
  if (chars.filter(isLetter).length < 2) return 'format';
  return null;
}

/** values: {name, phone, method, address, comment, consent}; mode 'order' | 'lead'. Returns {field: code}. */
export function validateForm(values, mode = 'order') {
  const errors = {};
  const nameErr = nameError(values.name);
  if (nameErr) errors.name = nameErr;
  if (!clean(values.phone)) errors.phone = 'required';
  else if (!normalizePhone(values.phone)) errors.phone = 'format';
  if (mode === 'order' && values.method === 'delivery') {
    const address = clean(values.address);
    if (!address) errors.address = 'required';
    else if (address.length < 5 || address.length > 200) errors.address = 'length';
  }
  if (clean(values.comment).length > 500) errors.comment = 'length';
  if (values.consent !== true) errors.consent = 'consent';
  return errors;
}

/* ---------- Request bodies ---------- */
export function orderBody(cart, values, lang, key) {
  const delivery =
    values.method === 'delivery' ? { method: 'delivery', address: clean(values.address) } : { method: 'pickup' };
  return {
    items: cart.map(({ kind, id, qty }) => ({ kind, id, qty })),
    customer: { name: clean(values.name), phone: clean(values.phone) },
    delivery,
    comment: clean(values.comment),
    lang,
    consent: values.consent === true,
    idempotencyKey: key,
  };
}

export function leadBody(courseId, values, lang, key) {
  return {
    courseId,
    name: clean(values.name),
    phone: clean(values.phone),
    comment: clean(values.comment),
    lang,
    consent: values.consent === true,
    idempotencyKey: key,
  };
}

export function newKey() {
  if (globalThis.crypto && typeof globalThis.crypto.randomUUID === 'function') return globalThis.crypto.randomUUID();
  const b = globalThis.crypto.getRandomValues(new Uint8Array(16));
  b[6] = (b[6] & 0x0f) | 0x40;
  b[8] = (b[8] & 0x3f) | 0x80;
  const h = [...b].map((x) => x.toString(16).padStart(2, '0')).join('');
  return `${h.slice(0, 8)}-${h.slice(8, 12)}-${h.slice(12, 16)}-${h.slice(16, 20)}-${h.slice(20)}`;
}

/**
 * Keeps one idempotency key per request content: a retry of the same content (network error, double tap) reuses
 * the key, so the server makes one order; changed content gets a new key. reset() after success.
 */
export class KeyKeeper {
  constructor() {
    this.key = null;
    this.content = null;
  }

  keyFor(content) {
    const text = JSON.stringify(content);
    if (this.key === null || this.content !== text) {
      this.key = newKey();
      this.content = text;
    }
    return this.key;
  }

  reset() {
    this.key = null;
    this.content = null;
  }
}

/* ---------- Network ---------- */
/** {ok, status, data} or {ok: false, status: 0} on a network failure / timeout. */
export async function postJson(url, body, timeoutMs = 15000) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), timeoutMs);
  try {
    const res = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
      body: JSON.stringify(body),
      signal: ctrl.signal,
      credentials: 'same-origin',
    });
    let data = null;
    try {
      data = await res.json();
    } catch {
      data = null;
    }
    return { ok: res.ok, status: res.status, data };
  } catch {
    return { ok: false, status: 0, data: null };
  } finally {
    clearTimeout(timer);
  }
}

export async function getJson(url, timeoutMs = 6000) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), timeoutMs);
  try {
    const res = await fetch(url, { headers: { Accept: 'application/json' }, signal: ctrl.signal });
    if (!res.ok) return null;
    return await res.json();
  } catch {
    return null;
  } finally {
    clearTimeout(timer);
  }
}

/* ---------- Order view tokens: this tab only (sessionStorage), never sent anywhere but our API ---------- */
export function saveToken(number, token, storage = globalThis.sessionStorage) {
  try {
    const map = JSON.parse(storage.getItem(TOKENS_KEY) || '{}');
    map[number] = token;
    storage.setItem(TOKENS_KEY, JSON.stringify(map));
  } catch {
    /* ignore */
  }
}

export function orderLink(number, token) {
  return `./?order=${encodeURIComponent(number)}&t=${encodeURIComponent(token)}`;
}

/** Delivery fee shown before submit: null = "to be agreed". */
export function previewFee(subtotal, method, config) {
  if (method !== 'delivery') return 0;
  const threshold = config ? config.freeDeliveryThreshold : null;
  if (threshold !== null && threshold !== undefined && subtotal >= threshold) return 0;
  if (!config || config.deliveryFee === null || config.deliveryFee === undefined) return null;
  return config.deliveryFee;
}

/* ---------- Card transfer with a receipt (stage 5b) ---------- */
export const RECEIPT_TYPES = ['image/jpeg', 'image/png', 'image/webp'];
export const RECEIPT_MAX_BYTES = 8 * 1024 * 1024;

/** The card for transfers from /api/site-config, or null when the owner has not turned it on. */
export function payCard(config) {
  const card = config && config.card;
  return card && typeof card.number === 'string' && card.number ? card : null;
}

/** null when the picked file can go, else 'type' / 'size' (the server checks again). */
export function receiptProblem(file) {
  if (!file || !RECEIPT_TYPES.includes(file.type)) return 'type';
  if (file.size > RECEIPT_MAX_BYTES) return 'size';
  return null;
}

/** File -> {type, data (base64, no data: prefix)}; null when it cannot be read. */
export function readReceipt(file) {
  return new Promise((resolve) => {
    const reader = new FileReader();
    reader.onload = () => {
      const text = String(reader.result || '');
      const comma = text.indexOf(',');
      resolve(comma > 0 ? { type: file.type, data: text.slice(comma + 1) } : null);
    };
    reader.onerror = () => resolve(null);
    reader.readAsDataURL(file);
  });
}
