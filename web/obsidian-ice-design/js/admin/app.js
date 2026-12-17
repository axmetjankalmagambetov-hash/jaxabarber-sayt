/**
 * Admin panel (stage 7). Owner's pick: variant C (inbox list) + variant A's search and bulk bar.
 * Login = the same sales-bot login as the site cabinet (HttpOnly cookie); /api/me says the staff role.
 * Every element is built with createElement + textContent (h()): no innerHTML with data.
 */
import { h, requestJson } from '../account.js';
import { formatPrice } from '../format.js';
import { A, ADMIN_LANGS, adminLang } from './i18n.js';
import { createCatalog } from './catalog.js';
import { createSettings } from './settings.js';
import { createStats } from './stats.js';

const LANG_KEY = 'jb-admin-lang';
const TZ = 'Asia/Tashkent';
const POLL_MS = 2000;
const POLL_LIMIT_MS = 10 * 60 * 1000;
const REFRESH_MS = 30000;
const NEXT = { new: 'preparing', preparing: 'ready', ready: 'delivered' };
const FILTERS = ['open', 'new', 'preparing', 'ready', 'delivered', 'cancelled', 'all'];
const TABS = [
  { id: 'orders', icon: 'list', roles: ['owner', 'manager'] },
  { id: 'stats', icon: 'chart', roles: ['owner', 'manager'] },
  { id: 'catalog', icon: 'grid', roles: ['owner', 'manager'] },
  { id: 'masters', icon: 'user', roles: ['owner', 'master'] },
  { id: 'settings', icon: 'gear', roles: ['owner'] },
  { id: 'more', icon: 'dots', roles: ['owner', 'manager', 'master'] },
];
const ICONS = {
  list: ['M4 6h16', 'M4 12h16', 'M4 18h10'],
  chart: ['M4 20h16', 'M7 16v-5', 'M12 16V6', 'M17 16v-8'],
  grid: ['M4 4h7v7H4z', 'M13 4h7v7h-7z', 'M4 13h7v7H4z', 'M13 13h7v7h-7z'],
  user: ['M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8z', 'M4 20c1.5-3.5 4.5-5 8-5s6.5 1.5 8 5'],
  gear: ['M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6z', 'M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z'],
  dots: ['M5 12h.01', 'M12 12h.01', 'M19 12h.01'],
  search: ['M11 18a7 7 0 1 0 0-14 7 7 0 0 0 0 14z', 'M20 20l-4-4'],
  close: ['M6 6l12 12', 'M18 6L6 18'],
  phone: ['M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2'],
};

const api = {
  me: () => requestJson('GET', '/api/me'),
  start: () => requestJson('POST', '/api/auth/login/start', {}),
  status: () => requestJson('GET', '/api/auth/login/status'),
  code: (code) => requestJson('POST', '/api/auth/code', { code }),
  logout: () => requestJson('POST', '/api/auth/logout', {}),
  orders: (status, q) => {
    const p = new URLSearchParams();
    if (status && status !== 'all') p.set('status', status);
    if (q) p.set('q', q);
    return requestJson('GET', `/api/admin/orders${p.toString() ? `?${p}` : ''}`);
  },
  order: (n) => requestJson('GET', `/api/admin/orders/${encodeURIComponent(n)}`),
  move: (n, to) => requestJson('POST', `/api/admin/orders/${encodeURIComponent(n)}/status`, { to }),
};

const st = {
  lang: 'qq', me: null, tab: 'orders', filter: 'open', q: '', searchOpen: false, hint: '',
  orders: null, counts: {}, selected: new Set(), busy: false, sheet: null, timer: 0, poll: 0, link: '',
};
const els = { app: document.getElementById('app'), tabbar: document.getElementById('tabbar'), toast: document.getElementById('toast') };
const t = () => A[st.lang];

/* ---------- helpers ---------- */
function icon(name) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('class', 'ico');
  svg.setAttribute('aria-hidden', 'true');
  for (const d of ICONS[name]) {
    const p = document.createElementNS('http://www.w3.org/2000/svg', 'path');
    p.setAttribute('d', d);
    svg.append(p);
  }
  return svg;
}
const money = (n) => formatPrice(n || 0, t().sum);
const title = (i18n) => (i18n && typeof i18n === 'object' ? i18n[st.lang] || i18n.qq || Object.values(i18n)[0] : '') || '';
const partsOf = (iso) => {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return null;
  const f = new Intl.DateTimeFormat('en-GB', { timeZone: TZ, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hour12: false });
  const o = Object.fromEntries(f.formatToParts(d).map((p) => [p.type, p.value]));
  return { day: `${o.year}-${o.month}-${o.day}`, label: `${o.day}.${o.month}.${o.year}`, time: `${o.hour}:${o.minute}` };
};
function dayLabel(day, label) {
  const today = partsOf(new Date().toISOString()).day;
  const y = partsOf(new Date(Date.now() - 864e5).toISOString()).day;
  return day === today ? t().today : day === y ? t().yesterday : label;
}
let toastTimer = 0;
function toast(text, bad = false) {
  els.toast.textContent = text;
  els.toast.className = bad ? 'toast bad' : 'toast';
  els.toast.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { els.toast.hidden = true; }, 3200);
}
function setLang(lang) {
  st.lang = adminLang(lang);
  document.documentElement.lang = { qq: 'kaa', uz: 'uz', ru: 'ru' }[st.lang];
  try { localStorage.setItem(LANG_KEY, st.lang); } catch { /* private mode */ }
}
function langChips() {
  return h('div', { class: 'langs', role: 'group', 'aria-label': t().lang },
    ADMIN_LANGS.map((l) => h('button', { type: 'button', class: `chip${l === st.lang ? ' on' : ''}`, 'aria-pressed': String(l === st.lang),
      text: { qq: 'Qaraqalpaqsha', uz: "O'zbekcha", ru: 'Русский' }[l], onclick: () => { setLang(l); render(); } })));
}

/* ---------- login ---------- */
function stopPoll() { clearInterval(st.poll); st.poll = 0; }
async function prepareLink() {
  const r = await api.start();
  if (r.ok && r.data && typeof r.data.deepLink === 'string' && r.data.deepLink.startsWith('https://t.me/')) {
    st.link = r.data.deepLink;
    return true;
  }
  return false;
}
function startPoll() {
  stopPoll();
  const began = Date.now();
  st.poll = setInterval(async () => {
    if (document.visibilityState !== 'visible') return;
    if (Date.now() - began > POLL_LIMIT_MS) { stopPoll(); st.link = ''; render(); return; }
    const r = await api.status();
    if (r.ok && r.data && r.data.state === 'confirmed') { stopPoll(); st.link = ''; await boot(); }
  }, POLL_MS);
}
function renderLogin(message = '') {
  const x = t();
  const msg = h('p', { class: 'msg', text: message, hidden: !message });
  const go = h('a', { class: 'btn btn-ice btn-full', href: st.link || '#', target: '_blank', rel: 'noopener noreferrer',
    'aria-disabled': st.link ? null : 'true', text: x.loginBtn,
    onclick: (e) => { if (!st.link) { e.preventDefault(); return; } wait.hidden = false; startPoll(); } });
  const wait = h('p', { class: 'muted', text: x.waiting, hidden: true });
  const input = h('input', { inputmode: 'numeric', autocomplete: 'one-time-code', maxlength: '6', 'aria-label': x.codeLabel, placeholder: '••••••' });
  input.addEventListener('input', () => { input.value = input.value.replace(/\D/g, '').slice(0, 6); });
  const form = h('form', {}, input, h('button', { class: 'btn', type: 'submit', text: x.codeBtn }));
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    if (!/^\d{6}$/.test(input.value)) { msg.textContent = x.codeBad; msg.hidden = false; return; }
    const r = await api.code(input.value);
    if (r.ok) return boot();
    msg.textContent = r.status === 0 ? x.netError : x.codeBad;
    msg.hidden = false;
  });
  els.tabbar.hidden = true;
  els.app.replaceChildren(h('section', { class: 'login' },
    h('h1', { text: x.loginTitle }), h('p', { text: x.loginText }), go, wait,
    h('p', { class: 'muted', text: x.codeLabel }), form, msg, langChips()));
  if (!st.link) prepareLink().then((ok) => { if (ok && !st.me) { go.href = st.link; go.removeAttribute('aria-disabled'); } else if (!ok) { msg.textContent = x.netError; msg.hidden = false; } });
}
function renderNoAccess() {
  els.tabbar.hidden = true;
  els.app.replaceChildren(h('section', { class: 'login' },
    h('h1', { text: t().loginTitle }), h('p', { text: t().noAccess }),
    h('button', { class: 'btn', type: 'button', text: t().logout, onclick: logout }), langChips()));
}
async function logout() {
  await api.logout();
  st.me = null; st.orders = null; st.selected.clear();
  render();
}

/* ---------- tab bar ---------- */
function tabsFor(role) { return TABS.filter((x) => x.roles.includes(role)); }
function renderTabbar() {
  const tabs = tabsFor(st.me.role);
  els.tabbar.style.gridTemplateColumns = `repeat(${tabs.length}, 1fr)`;
  els.tabbar.replaceChildren(...tabs.map((x) => {
    const a = h('a', { class: `tab${st.tab === x.id ? ' on' : ''}`, href: `#${x.id}`, 'aria-current': st.tab === x.id ? 'page' : null },
      icon(x.icon), h('span', { text: t()[x.id] }));
    if (x.id === 'orders' && st.counts.new) a.append(h('i', { class: 'dot', text: String(st.counts.new), 'aria-label': `${t().new}: ${st.counts.new}` }));
    return a;
  }));
  els.tabbar.hidden = false;
}

/* ---------- orders ---------- */
async function loadOrders() {
  const r = await api.orders(st.filter, st.q);
  if (r.status === 401) { st.me = null; return render(); }
  if (r.status === 422) { st.hint = t().searchHint; st.orders = []; return renderOrders(); }
  if (!r.ok || !r.data) { toast(t().netError, true); if (!st.orders) st.orders = []; return renderOrders(); }
  st.hint = '';
  st.orders = r.data.items;
  st.counts = r.data.counts || {};
  const alive = new Set(st.orders.map((o) => o.number));
  for (const n of [...st.selected]) if (!alive.has(n)) st.selected.delete(n);
  renderOrders();
  renderTabbar();
}
function chipCount(f) {
  const c = st.counts;
  if (f === 'open') return (c.new || 0) + (c.preparing || 0) + (c.ready || 0);
  if (f === 'all') return null;
  return c[f] || 0;
}
function renderOrders() {
  const x = t();
  const head = h('div', { class: 'head' }, h('h1', { class: 'title', text: x.orders }),
    h('span', { class: 'role', text: x.role[st.me.role] || '' }),
    h('button', { type: 'button', class: `icon-btn${st.searchOpen ? ' on' : ''}`, 'aria-label': x.search, 'aria-expanded': String(st.searchOpen),
      onclick: () => { st.searchOpen = !st.searchOpen; if (!st.searchOpen && st.q) { st.q = ''; loadOrders(); } renderOrders(); } }, icon('search')));
  const chips = h('div', { class: 'chips', role: 'group' }, FILTERS.map((f) => {
    const n = chipCount(f);
    const label = x[f];
    return h('button', { type: 'button', class: `chip${st.filter === f ? ' on' : ''}`, 'aria-pressed': String(st.filter === f),
      onclick: () => { st.filter = f; st.selected.clear(); st.orders = null; renderOrders(); loadOrders(); } },
    label, n ? h('b', { text: String(n) }) : null);
  }));
  const parts = [head, chips];
  if (st.searchOpen) {
    const input = h('input', { type: 'search', inputmode: 'search', value: st.q, placeholder: x.search, 'aria-label': x.search, enterkeyhint: 'search' });
    const form = h('form', { class: 'search', role: 'search' }, icon('search'), input,
      st.q ? h('button', { type: 'button', class: 'link', 'aria-label': x.clear, onclick: () => { st.q = ''; loadOrders(); } }, icon('close')) : null);
    form.addEventListener('submit', (e) => { e.preventDefault(); st.q = input.value.trim(); st.orders = null; renderOrders(); loadOrders(); });
    parts.push(form);
    if (st.hint) parts.push(h('p', { class: 'hint', text: st.hint }));
    if (!st.q) setTimeout(() => input.focus({ preventScroll: true }), 0);
  }
  if (st.orders === null) {
    parts.push(h('div', { class: 'skeleton' }), h('div', { class: 'skeleton' }), h('div', { class: 'skeleton' }));
  } else if (!st.orders.length) {
    parts.push(h('div', { class: 'empty' }, h('p', { text: x.empty }),
      st.filter !== 'all' || st.q ? h('button', { class: 'btn', type: 'button', text: x.reset,
        onclick: () => { st.filter = 'all'; st.q = ''; st.orders = null; renderOrders(); loadOrders(); } }) : null));
  } else {
    let lastDay = '';
    for (const o of st.orders) {
      const p = partsOf(o.createdAt) || { day: '', label: '', time: '' };
      if (p.day !== lastDay) { parts.push(h('p', { class: 'day', text: dayLabel(p.day, p.label) })); lastDay = p.day; }
      parts.push(orderRow(o, p.time));
    }
  }
  parts.push(bulkBar());
  els.app.replaceChildren(...parts);
}
function orderRow(o, time) {
  const x = t();
  const sel = st.selected.has(o.number);
  const more = o.itemCount > 1 ? ` +${o.itemCount - 1}` : '';
  const canSelect = Boolean(NEXT[o.status]);
  return h('div', { class: `row st-${o.status}${sel ? ' sel' : ''}` },
    canSelect ? h('button', { type: 'button', class: 'check', 'aria-pressed': String(sel), 'aria-label': `${o.number}`,
      onclick: () => { if (sel) st.selected.delete(o.number); else st.selected.add(o.number); renderOrders(); } }, h('span')) : h('span', { class: 'check' }),
    h('button', { type: 'button', class: 'open', onclick: () => { location.hash = `#orders/${o.number}`; } },
      h('span', { class: 'stripe' }),
      h('span', { class: 'body' },
        h('span', { class: 'line' }, h('span', { class: 'who', text: o.name || '—' }), h('span', { class: 'time', text: time })),
        h('span', { class: 'line' }, h('span', { class: 'item', text: `${title(o.firstItem)}${more}` }), h('span', { class: 'sum', text: money(o.total) })),
        h('span', { class: 'line' }, h('span', { class: 'mono', text: o.number }),
          h('span', { class: `badge st-${o.status}`, text: x[o.status] || o.status })))));
}
function bulkBar() {
  const x = t();
  const picked = (st.orders || []).filter((o) => st.selected.has(o.number));
  const bar = h('div', { class: 'bulk', hidden: picked.length === 0 });
  if (!picked.length) return bar;
  const kinds = new Set(picked.map((o) => o.status));
  const to = kinds.size === 1 ? NEXT[[...kinds][0]] : null;
  bar.append(h('span', { class: 'count', text: String(picked.length) }), h('span', { text: x.selected }),
    h('button', { type: 'button', class: 'link', text: x.clear, onclick: () => { st.selected.clear(); renderOrders(); } }),
    to ? h('button', { type: 'button', class: 'btn btn-ice', disabled: st.busy, text: x.to[to], onclick: () => moveMany(picked, to) })
      : h('span', { class: 'note', text: x.mixed }));
  return bar;
}
async function moveMany(picked, to) {
  if (st.busy) return;
  st.busy = true;
  renderOrders();
  let failed = 0;
  for (const o of picked) {
    const r = await api.move(o.number, to);
    if (!r.ok) failed += 1;
  }
  st.busy = false;
  st.selected.clear();
  toast(failed ? t().partly.replace('{n}', String(failed)) : t().done, failed > 0);
  await loadOrders();
}

/* ---------- one order (sheet) ---------- */
function closeSheet() {
  document.querySelector('.sheet-bg')?.remove();
  document.body.classList.remove('locked');
  st.sheet = null;
}
async function openSheet(number) {
  closeSheet();
  st.sheet = number;
  const r = await api.order(number);
  if (st.sheet !== number) return;
  if (!r.ok || !r.data) { toast(r.status === 404 ? `${number}: 404` : t().netError, true); location.hash = '#orders'; return; }
  renderSheet(r.data);
}
function renderSheet(o) {
  const x = t();
  document.querySelector('.sheet-bg')?.remove();
  const kv = (k, v, cls = 'kv') => h('div', { class: cls }, h('span', { text: k }), h('span', { text: v }));
  const items = h('div', { class: 'block' }, h('h3', { text: x.items }),
    o.items.map((i) => kv(`${title(i.title)} × ${i.qty}`, money(i.lineTotal))),
    o.discountTotal ? kv(x.discount, `−${money(o.discountTotal)}`) : null,
    o.deliveryMethod === 'delivery' ? kv(x.fee, o.deliveryFee == null ? '—' : money(o.deliveryFee)) : null,
    kv(x.total, money(o.total), 'kv total'));
  const pay = h('div', { class: 'block' }, h('h3', { text: x.payment }),
    kv(x[o.paymentMethod] || o.paymentMethod, o.paymentStatus === 'cancelled' ? x.pay_cancelled : x[o.paymentStatus] || o.paymentStatus),
    kv(x[o.deliveryMethod] || o.deliveryMethod, ''));
  const tel = (o.phone || '').replace(/[^\d+]/g, '');
  const who = h('div', { class: 'block' }, h('h3', { text: x.customer }), kv(x.customer, o.name || '—'), kv(x.phone, o.phone || '—'),
    o.address ? kv(x.address, o.address) : null, o.comment ? kv(x.comment, o.comment) : null,
    tel ? h('a', { class: 'btn call', href: `tel:${tel}` }, icon('phone'), x.call) : null);
  const actions = h('div', { class: 'actions' }, (o.next || []).filter((s) => s !== 'cancelled').map((s) =>
    h('button', { type: 'button', class: 'btn btn-ice btn-full', text: x.to[s], onclick: (e) => moveOne(o, s, e.currentTarget) })),
  (o.next || []).includes('cancelled') ? h('button', { type: 'button', class: 'btn btn-danger btn-full', text: x.to.cancelled,
    onclick: (e) => { if (window.confirm(x.confirmCancel)) moveOne(o, 'cancelled', e.currentTarget); } }) : null);
  const p = partsOf(o.createdAt);
  const sheet = h('div', { class: 'sheet', role: 'dialog', 'aria-modal': 'true', 'aria-label': o.number },
    h('div', { class: 'grab' }),
    h('div', { class: 'sheet-head' }, h('span', { class: 'mono', text: o.number }), h('span', { class: `badge st-${o.status}`, text: x[o.status] }),
      h('button', { type: 'button', class: 'icon-btn', 'aria-label': x.close, onclick: () => { location.hash = '#orders'; } }, icon('close'))),
    p ? h('p', { class: 'muted', text: `${dayLabel(p.day, p.label)} · ${p.time}` }) : null,
    actions, items, pay, who);
  const bg = h('div', { class: 'sheet-bg', onclick: (e) => { if (e.target === bg) location.hash = '#orders'; } }, sheet);
  document.body.append(bg);
  document.body.classList.add('locked');
  sheet.querySelector('.icon-btn').focus({ preventScroll: true });
}
async function moveOne(o, to, btn) {
  btn.disabled = true;
  const r = await api.move(o.number, to);
  if (r.ok && r.data) { toast(t().done); renderSheet(r.data); }
  else if (r.status === 409 && r.data && r.data.order) { toast(t().stale, true); renderSheet(r.data.order); }
  else { toast(t().netError, true); btn.disabled = false; }
  loadOrders();
}

/* ---------- other tabs (later parts of stage 7) ---------- */
function renderSoon() {
  const x = t();
  const parts = [h('div', { class: 'head' }, h('h1', { class: 'title', text: x[st.tab] }), h('span', { class: 'role', text: x.role[st.me.role] || '' }))];
  if (st.tab === 'more') {
    parts.push(h('p', { class: 'muted', text: st.me.name || '' }), langChips(),
      h('div', { class: 'actions' }, h('button', { type: 'button', class: 'btn btn-full', text: x.logout, onclick: logout })));
  } else {
    parts.push(h('div', { class: 'empty' }, h('p', { text: x.soon })));
  }
  els.app.replaceChildren(...parts);
}

/* ---------- routing ---------- */
function route() {
  if (!st.me || !['owner', 'manager', 'master'].includes(st.me.role)) return render();
  const [tab, number] = location.hash.replace(/^#/, '').split('/');
  const allowed = tabsFor(st.me.role).map((x) => x.id);
  st.tab = allowed.includes(tab) ? tab : allowed[0];
  if (st.tab !== 'orders' || !number) closeSheet();
  if (st.tab !== 'catalog') catalog.close();
  if (st.tab !== 'masters') people.close();
  if (st.tab !== 'settings') settings.close();
  if (st.tab !== 'stats') stats.close();
  render();
  if (st.tab === 'orders' && number && /^JB-\d{1,9}$/i.test(number)) openSheet(number.toUpperCase());
}
function render() {
  if (!st.me) return renderLogin();
  if (!['owner', 'manager', 'master'].includes(st.me.role)) return renderNoAccess();
  renderTabbar();
  if (st.tab === 'orders') { renderOrders(); if (st.orders === null) loadOrders(); } else if (st.tab === 'catalog') catalog.render(); else if (st.tab === 'masters') people.render(); else if (st.tab === 'settings') settings.render(); else if (st.tab === 'stats') stats.render(); else renderSoon();
}
function autoRefresh() {
  clearInterval(st.timer);
  st.timer = setInterval(() => {
    if (document.visibilityState === 'visible' && st.me && st.tab === 'orders' && !st.sheet && !st.selected.size && !st.busy) loadOrders();
  }, REFRESH_MS);
}

async function boot() {
  const params = new URLSearchParams(location.search);
  let saved = null;
  try { saved = localStorage.getItem(LANG_KEY); } catch { /* ignore */ }
  const r = await api.me();
  const me = r.ok && r.data && r.data.loggedIn ? r.data : null;
  setLang(params.get('lang') || saved || (me && me.lang) || 'qq');
  st.me = me;
  st.orders = null;
  if (!me && r.status === 0) { renderLogin(t().netError); return; }
  route();
  autoRefresh();
}

const catDeps = { app: els.app, t, lang: () => st.lang, role: () => st.me && st.me.role, money, title, icon, toast };
const catalog = createCatalog(catDeps, { kinds: ['products', 'bundles', 'courses', 'categories'], titleKey: 'catalog' });
const settings = createSettings({ app: els.app, t, lang: () => st.lang, icon, toast });
const stats = createStats({ app: els.app, t, lang: () => st.lang, money, title, toast });
const people = createCatalog(catDeps, { kinds: ['masters', 'services', 'works'], titleKey: 'masters' });
window.addEventListener('hashchange', route);
document.addEventListener('keydown', (e) => {
  if (e.key !== 'Escape') return;
  if (st.sheet) location.hash = '#orders';
  else if (catalog.isOpen()) catalog.close();
  else if (people.isOpen()) people.close();
});
boot();
