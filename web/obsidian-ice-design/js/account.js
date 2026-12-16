/**
 * Login through the sales bot and the personal cabinet (stage 6A; owner's picks: login A, cabinet C).
 * Every element is built with createElement + textContent: no innerHTML with data. The session cookie is HttpOnly:
 * this file never sees it; GET /api/me answers 401 when logged out.
 */

const POLL_MS = 2000;
const POLL_LIMIT_MS = 10 * 60 * 1000;

/* ---------- API ---------- */
export async function requestJson(method, url, body, timeoutMs = 10000) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), timeoutMs);
  try {
    const opts = { method, headers: { Accept: 'application/json' }, signal: ctrl.signal, credentials: 'same-origin' };
    if (method !== 'GET') {
      opts.headers['Content-Type'] = 'application/json';
      opts.body = JSON.stringify(body || {});
    }
    const res = await fetch(url, opts);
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

export const api = {
  me: () => requestJson('GET', '/api/me'),
  patchMe: (body) => requestJson('PATCH', '/api/me', body),
  start: () => requestJson('POST', '/api/auth/login/start', {}),
  status: () => requestJson('GET', '/api/auth/login/status'),
  code: (code) => requestJson('POST', '/api/auth/code', { code }),
  logout: () => requestJson('POST', '/api/auth/logout', {}),
  orders: () => requestJson('GET', '/api/me/orders'),
  favs: () => requestJson('GET', '/api/me/favorites'),
  putFav: (slug) => requestJson('PUT', `/api/me/favorites/${encodeURIComponent(slug)}`, {}),
  delFav: (slug) => requestJson('DELETE', `/api/me/favorites/${encodeURIComponent(slug)}`, {}),
  mergeFavs: (slugs) => requestJson('POST', '/api/me/favorites/merge', { slugs }),
  addresses: () => requestJson('GET', '/api/me/addresses'),
  addAddress: (text, label) => requestJson('POST', '/api/me/addresses', label ? { text, label } : { text }),
  delAddress: (id) => requestJson('DELETE', `/api/me/addresses/${encodeURIComponent(id)}`, {}),
  reviews: (slug, target = 'product') =>
    requestJson('GET', `/api/reviews?target=${target === 'master' ? 'master' : 'product'}&slug=${encodeURIComponent(slug)}`),
  postReview: (slug, rating, text, target = 'product') =>
    requestJson('POST', '/api/reviews', { target: target === 'master' ? 'master' : 'product', slug, rating, text }),
};

/** Anonymous page view / booking click (no cookie read on the server). Never throws, never waits. */
export function sendEvent(kind, extra = {}) {
  try {
    fetch('/api/events', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ kind, path: location.pathname + location.hash, ...extra }),
      keepalive: true,
      credentials: 'omit',
    }).catch(() => {});
  } catch {
    /* ignore */
  }
}

/* ---------- small DOM helper ---------- */
export function h(tag, attrs = {}, ...children) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v === null || v === undefined || v === false) continue;
    if (k === 'class') el.className = v;
    else if (k === 'text') el.textContent = v;
    else if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, v === true ? '' : String(v));
  }
  for (const c of children.flat()) {
    if (c === null || c === undefined || c === false) continue;
    el.append(c instanceof Node ? c : document.createTextNode(String(c)));
  }
  return el;
}

export function fill(template, n) {
  return String(template).replace('{n}', String(n));
}

const TG_ICON =
  '<svg width="34" height="34" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M21.9 4.3 18.7 19.4c-.2 1-.9 1.3-1.7.8l-4.8-3.5-2.3 2.2c-.3.3-.5.5-1 .5l.3-4.9 8.9-8c.4-.3-.1-.5-.6-.2L6.5 13.2 1.8 11.7c-1-.3-1-1 .2-1.5L20.6 3c.8-.3 1.6.2 1.3 1.3z"/></svg>';

function tgCircle() {
  const el = h('div', { class: 'acc-tg' });
  el.innerHTML = TG_ICON; // a constant, no data
  return el;
}

export function statusLabel(order, s) {
  const map = {
    new: s.stNew,
    preparing: s.stPreparing,
    ready: order.deliveryMethod === 'delivery' ? s.stReadyD : s.stReady,
    delivered: s.stDelivered,
    cancelled: s.stCancelled,
  };
  return map[order.status] || order.status;
}

const STATUS_CLASS = { new: 'acc-chip-i', preparing: 'acc-chip-a', ready: 'acc-chip-i', delivered: 'acc-chip-g', cancelled: 'acc-chip-r' };

function shortDate(iso) {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return '';
  const p = (x) => String(x).padStart(2, '0');
  return `${p(d.getDate())}.${p(d.getMonth() + 1)}.${d.getFullYear()}`;
}

/**
 * The cabinet controller.
 * deps: { body, foot, title, back, t: () => strings, langNames, langs, getLang, setLang(lang),
 *         formatPrice(n), products: () => [{id, name}], openProduct(slug), showToast(msg), onSession(profile|null) }
 */
export function createAccount(deps) {
  const st = {
    profile: null,
    view: 'login',
    link: '',
    linkAt: 0,
    starting: null,
    pollTimer: 0,
    pollStart: 0,
    message: '',
    orders: null,
    favs: null,
    addresses: null,
    busy: false,
  };

  const s = () => deps.t().account;

  function setSession(profile) {
    st.profile = profile;
    deps.onSession(profile);
  }

  async function refresh() {
    const r = await api.me();
    setSession(r.ok && r.data && r.data.loggedIn ? r.data : null);
    return st.profile;
  }

  /* ---------- login link (prepared before the tap, so the bot opens straight from the click) ---------- */
  function linkFresh() {
    return st.link && Date.now() - st.linkAt < 9 * 60 * 1000;
  }

  async function prepareLink() {
    if (linkFresh()) return true;
    if (!st.starting) {
      st.starting = api.start().then((r) => {
        st.starting = null;
        if (r.ok && r.data && typeof r.data.deepLink === 'string' && r.data.deepLink.startsWith('https://t.me/')) {
          st.link = r.data.deepLink;
          st.linkAt = Date.now();
          return true;
        }
        st.message = r.status === 0 ? s().netError : s().unavailable;
        return false;
      });
    }
    return st.starting;
  }

  function botUrl() {
    return st.link ? st.link.split('?')[0] : '';
  }

  /* ---------- polling while the person is in Telegram ---------- */
  function stopPoll() {
    clearInterval(st.pollTimer);
    st.pollTimer = 0;
  }

  async function pollOnce() {
    if (st.view !== 'wait' || document.visibilityState !== 'visible') return;
    if (Date.now() - st.pollStart > POLL_LIMIT_MS) {
      stopPoll();
      st.link = '';
      st.message = s().expired;
      show('login');
      return;
    }
    const r = await api.status();
    if (st.view !== 'wait' || !r.ok || !r.data) return;
    if (r.data.state === 'confirmed') {
      stopPoll();
      st.link = '';
      await loggedIn();
    } else if (r.data.state === 'expired') {
      stopPoll();
      st.link = '';
      st.message = s().expired;
      show('login');
    }
  }

  function startPoll() {
    stopPoll();
    st.pollStart = Date.now();
    st.pollTimer = setInterval(pollOnce, POLL_MS);
  }

  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'visible' && st.view === 'wait') pollOnce();
  });

  async function loggedIn() {
    const profile = await refresh();
    st.orders = st.favs = st.addresses = null;
    st.message = '';
    if (profile) {
      deps.showToast(s().loggedIn);
      show('menu');
    } else {
      st.message = s().netError;
      show('login');
    }
  }

  /* ---------- views ---------- */
  function show(view) {
    if (view !== 'wait') stopPoll();
    st.view = view;
    render();
  }

  function render() {
    const x = s();
    const sub = ['orders', 'favs', 'addresses', 'lang'].includes(st.view);
    deps.back.hidden = !(sub || st.view === 'code');
    deps.back.setAttribute('aria-label', x.back);
    const titles = { login: x.loginTitle, wait: x.loginTitle, code: x.codeTitle, menu: x.title, orders: x.orders,
      favs: x.favs, addresses: x.addresses, lang: x.lang };
    deps.title.textContent = titles[st.view] || x.title;
    const views = { login: viewLogin, wait: viewWait, code: viewCode, menu: viewMenu, orders: viewOrders, favs: viewFavs,
      addresses: viewAddresses, lang: viewLang };
    deps.body.replaceChildren();
    deps.foot.replaceChildren();
    (views[st.view] || viewLogin)();
    deps.foot.hidden = deps.foot.childElementCount === 0;
  }

  function note() {
    return st.message ? h('p', { class: 'acc-msg', role: 'alert', text: st.message }) : document.createTextNode('');
  }

  function tgButton(cls, text) {
    const a = h('a', { class: cls, href: st.link || '#', target: '_blank', rel: 'noopener noreferrer', text,
      'aria-disabled': st.link ? null : 'true' });
    a.addEventListener('click', (e) => {
      if (!st.link) {
        e.preventDefault();
        prepareLink().then(render);
        return;
      }
      st.message = '';
      if (st.view !== 'wait') setTimeout(() => show('wait'), 0);
      startPoll();
    });
    return a;
  }

  function viewLogin() {
    const x = s();
    deps.body.append(
      tgCircle(),
      h('p', { class: 'acc-h', text: x.tgTitle }),
      h('p', { class: 'acc-mut acc-c', text: x.tgLead }),
      h('ol', { class: 'acc-steps' }, h('li', { text: x.step1 }), h('li', { text: x.step2 }), h('li', { text: x.step3 })),
      note(),
      h('p', { class: 'acc-c' }, h('button', { type: 'button', class: 'acc-link', id: 'acc-code-link', text: x.codeLink,
        onclick: () => { st.message = ''; show('code'); } })),
    );
    deps.foot.append(tgButton('pill-cta pill-cta-primary pill-cta-full', x.tgBtn));
    if (!linkFresh()) prepareLink().then((ok) => { if (st.view === 'login' && (ok || st.message)) render(); });
  }

  function viewWait() {
    const x = s();
    deps.body.append(
      tgCircle(),
      h('div', { class: 'acc-wait', role: 'status' }, h('div', { class: 'acc-spin', 'aria-hidden': 'true' }),
        h('b', { text: x.waitTitle }), h('p', { class: 'acc-mut', text: x.waitText })),
      h('p', { class: 'acc-c' }, tgButton('acc-link', x.reopen)),
      h('p', { class: 'acc-c' }, h('button', { type: 'button', class: 'acc-link', text: x.codeLink,
        onclick: () => show('code') })),
    );
    deps.foot.append(h('button', { type: 'button', class: 'pill-cta pill-cta-ghost pill-cta-full', text: x.cancel,
      onclick: () => show('login') }));
  }

  function viewCode() {
    const x = s();
    const input = h('input', { id: 'acc-code', class: 'acc-input acc-code', type: 'text', inputmode: 'numeric',
      autocomplete: 'one-time-code', maxlength: '6', pattern: '[0-9]*', 'aria-describedby': 'acc-code-msg' });
    const msg = h('p', { id: 'acc-code-msg', class: 'acc-msg', role: 'alert', text: st.message });
    msg.hidden = !st.message;
    const form = h('form', { id: 'acc-code-form', class: 'acc-form', novalidate: true },
      h('p', { class: 'acc-mut', text: x.codeText }),
      h('label', { for: 'acc-code', class: 'acc-label', text: x.codeLabel }), input, msg,
      botUrl() ? h('p', { class: 'acc-c' }, h('a', { class: 'acc-link', href: botUrl(), target: '_blank',
        rel: 'noopener noreferrer', text: x.openBot })) : null);
    input.addEventListener('input', () => { input.value = input.value.replace(/\D/g, '').slice(0, 6); });
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      if (st.busy) return;
      const code = input.value.trim();
      const say = (text) => { st.message = text; msg.textContent = text; msg.hidden = !text; };
      if (!/^\d{6}$/.test(code)) return say(x.codeFormat);
      st.busy = true;
      const r = await api.code(code);
      st.busy = false;
      if (r.ok) return loggedIn();
      if (r.status === 423) return say(x.codeLocked);
      if (r.status === 400 && r.data && typeof r.data.triesLeft === 'number') {
        return say(r.data.triesLeft > 0 ? fill(x.codeBad, r.data.triesLeft) : x.codeLocked);
      }
      if (r.status === 400) return say(x.codeFormat);
      return say(r.status === 0 ? x.netError : x.unavailable);
    });
    deps.body.append(form);
    deps.foot.append(h('button', { type: 'submit', form: 'acc-code-form', class: 'pill-cta pill-cta-primary pill-cta-full',
      text: x.codeBtn }));
    if (!botUrl()) prepareLink().then(() => { if (st.view === 'code' && botUrl()) render(); });
    setTimeout(() => input.focus({ preventScroll: true }), 0);
  }

  function row(icon, label, value, onclick, id) {
    return h('button', { type: 'button', class: 'acc-row', id, onclick },
      h('span', { class: 'acc-row-ico', 'aria-hidden': 'true', text: icon }), h('span', { class: 'acc-row-label', text: label }),
      value !== '' && value !== null && value !== undefined ? h('em', { text: String(value) }) : null,
      h('span', { class: 'acc-row-arrow', 'aria-hidden': 'true', text: '›' }));
  }

  function viewMenu() {
    const x = s();
    const p = st.profile || {};
    const initial = (p.name || '?').trim().charAt(0).toUpperCase() || '?';
    deps.body.append(
      h('div', { class: 'acc-prof' }, h('div', { class: 'acc-ava', 'aria-hidden': 'true', text: initial }),
        h('div', {}, h('b', { class: 'acc-name', text: p.name || '—' }), h('small', { class: 'acc-mut', text: p.phoneMasked || '' }))),
      row('📦', x.orders, st.orders ? st.orders.length : '', () => openSub('orders'), 'acc-row-orders'),
      row('♡', x.favs, st.favs ? st.favs.length : '', () => openSub('favs'), 'acc-row-favs'),
      row('📍', x.addresses, st.addresses ? st.addresses.length : '', () => openSub('addresses'), 'acc-row-addresses'),
      row('🌐', x.lang, deps.langNames[deps.getLang()] || '', () => show('lang'), 'acc-row-lang'),
      h('button', { type: 'button', id: 'acc-logout', class: 'acc-out', text: x.logout, onclick: logout }),
    );
    if (!st.orders || !st.favs || !st.addresses) loadCounts();
  }

  async function loadCounts() {
    const [o, f, a] = await Promise.all([
      st.orders ? null : api.orders(), st.favs ? null : api.favs(), st.addresses ? null : api.addresses(),
    ]);
    if (o && o.ok) st.orders = o.data.orders;
    if (f && f.ok) st.favs = f.data.slugs;
    if (a && a.ok) st.addresses = a.data.addresses;
    if (o && o.status === 401) return expiredSession();
    if (st.view === 'menu') render();
  }

  function expiredSession() {
    setSession(null);
    show('login');
  }

  async function openSub(view) {
    show(view);
    const loaders = { orders: api.orders, favs: api.favs, addresses: api.addresses };
    const r = await loaders[view]();
    if (r.status === 401) return expiredSession();
    if (r.ok) {
      if (view === 'orders') st.orders = r.data.orders;
      if (view === 'favs') st.favs = r.data.slugs;
      if (view === 'addresses') st.addresses = r.data.addresses;
    }
    if (st.view === view) render();
  }

  function empty(text) {
    return h('p', { class: 'acc-empty', text });
  }

  function viewOrders() {
    const x = s();
    if (!st.orders) return;
    if (!st.orders.length) return deps.body.append(empty(x.ordersEmpty));
    for (const o of st.orders) {
      const count = o.items.reduce((n, it) => n + it.qty, 0);
      deps.body.append(h('div', { class: 'acc-ord' },
        h('div', { class: 'acc-ord-r' }, h('b', { class: 'tabular-num', text: o.number }),
          h('span', { class: `acc-chip ${STATUS_CLASS[o.status] || ''}`, text: statusLabel(o, x) })),
        h('div', { class: 'acc-ord-r' }, h('small', { class: 'acc-mut', text: `${shortDate(o.createdAt)} · ${fill(x.items, count)}` }),
          h('b', { class: 'tabular-num', text: deps.formatPrice(o.total) }))));
    }
  }

  function viewFavs() {
    const x = s();
    if (!st.favs) return;
    const products = deps.products();
    const list = st.favs.map((slug) => products.find((p) => p.id === slug)).filter(Boolean);
    if (!list.length) return deps.body.append(empty(x.favsEmpty));
    for (const p of list) {
      deps.body.append(row('♡', p.name, deps.formatPrice(p.price), () => deps.openProduct(p.id)));
    }
  }

  function viewAddresses() {
    const x = s();
    if (!st.addresses) return;
    if (!st.addresses.length) deps.body.append(empty(x.addrEmpty));
    for (const a of st.addresses) {
      deps.body.append(h('div', { class: 'acc-addr' },
        h('div', { class: 'acc-addr-text' }, a.label ? h('b', { text: a.label }) : null, h('span', { text: a.text })),
        h('button', { type: 'button', class: 'acc-addr-del', 'aria-label': x.addrDelete, text: '×', onclick: async () => {
          const r = await api.delAddress(a.id);
          if (r.ok) st.addresses = st.addresses.filter((y) => y.id !== a.id);
          else deps.showToast(x.netError);
          render();
        } })));
    }
    if (st.addresses.length >= 5) return deps.body.append(h('p', { class: 'acc-mut', text: x.addrLimit }));
    const text = h('input', { id: 'acc-addr-text', class: 'acc-input', type: 'text', maxlength: '200', autocomplete: 'street-address',
      placeholder: x.addrPlaceholder, 'aria-label': x.addrPlaceholder });
    const label = h('input', { id: 'acc-addr-label', class: 'acc-input', type: 'text', maxlength: '40',
      placeholder: x.addrLabelPlaceholder, 'aria-label': x.addrLabelPlaceholder });
    const msg = h('p', { class: 'acc-msg', role: 'alert' });
    msg.hidden = true;
    const form = h('form', { id: 'acc-addr-form', class: 'acc-form', novalidate: true }, text, label, msg,
      h('button', { type: 'submit', class: 'pill-cta pill-cta-ghost pill-cta-full', text: x.addrAdd }));
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const value = text.value.trim();
      if (value.length < 5) { msg.textContent = x.addrShort; msg.hidden = false; return; }
      const r = await api.addAddress(value, label.value.trim());
      if (r.ok) { st.addresses = [...st.addresses, r.data]; render(); return; }
      msg.textContent = r.status === 409 ? x.addrLimit : r.status === 422 ? x.addrShort : x.netError;
      msg.hidden = false;
    });
    deps.body.append(form);
  }

  function viewLang() {
    for (const lang of deps.langs) {
      const on = lang === deps.getLang();
      deps.body.append(h('button', { type: 'button', class: `acc-row${on ? ' is-on' : ''}`, 'aria-pressed': on ? 'true' : 'false',
        'data-acc-lang': lang, onclick: () => {
          deps.setLang(lang);
          if (st.profile) api.patchMe({ lang }).then((r) => { if (r.ok) st.profile = { ...st.profile, ...r.data }; });
          show('menu');
        } }, h('span', { class: 'acc-row-label', text: deps.langNames[lang] }), on ? h('span', { text: '✓' }) : null));
    }
  }

  async function logout() {
    await api.logout();
    st.orders = st.favs = st.addresses = null;
    setSession(null);
    deps.showToast(s().loggedOut);
    show('login');
  }

  return {
    get profile() { return st.profile; },
    get addresses() { return st.addresses; },
    refresh,
    loadAddresses: async () => {
      if (st.addresses) return st.addresses;
      const r = await api.addresses();
      if (r.ok) st.addresses = r.data.addresses;
      return st.addresses || [];
    },
    setFavs(slugs) { st.favs = slugs; },
    open() {
      st.message = '';
      show(st.profile ? 'menu' : 'login');
    },
    close() { stopPoll(); if (st.view === 'wait') st.view = 'login'; },
    back() {
      st.message = '';
      show(st.profile ? 'menu' : 'login');
    },
    render,
  };
}
