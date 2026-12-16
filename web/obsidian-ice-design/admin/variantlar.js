// Stage 7 admin look variants (owner picks one; the others are deleted). ?v=a|b|c&lang=qq|uz
// Demo orders only (NAMUNA): product names and prices from data/catalog.js, people are placeholders.
const params = new URLSearchParams(location.search);
const V = ['a', 'b', 'c'].includes(params.get('v')) ? params.get('v') : 'a';
const L = params.get('lang') === 'uz' ? 'uz' : 'qq';
document.documentElement.lang = L === 'uz' ? 'uz' : 'kaa';
document.body.dataset.v = V;

const T = {
  qq: {
    orders: 'Buyırtpalar', catalog: 'Katalog', masters: 'Sheberler', settings: 'Sazlawlar', more: 'Kóbirek',
    all: 'Barlıǵı', open: 'Islenip atır', new: 'Jańa', preparing: 'Tayarlanbaqta', ready: 'Tayar',
    delivered: 'Jetkerildi', cancelled: 'Biykar', search: 'Nomer yamasa telefonnıń sońǵı 4 sanı',
    pickup: 'Alıp ketedi', delivery: 'Jetkeriw', cash: 'Naq pul', card: 'Kartaǵa', checking: 'Tekserilmekte',
    next: { new: 'Tayarlawdı baslaw', preparing: 'Tayar dep belgilew', ready: 'Berildi' },
    selected: 'tańlandı', clear: 'Tazalaw', showing: (a, b) => `${b} buyırtpadan ${a}`, today: 'Búgin',
    hello: 'Sálem, Jaxa', sample: 'NAMUNA', sum: "so'm", items: 'tovar', role: 'Iyesi',
  },
  uz: {
    orders: 'Buyurtmalar', catalog: 'Katalog', masters: 'Ustalar', settings: 'Sozlamalar', more: 'Köproq',
    all: 'Hammasi', open: 'Jarayonda', new: 'Yangi', preparing: 'Tayyorlanmoqda', ready: 'Tayyor',
    delivered: 'Yetkazildi', cancelled: 'Bekor', search: 'Raqam yoki telefonning oxirgi 4 raqami',
    pickup: 'Olib ketadi', delivery: 'Yetkazib beriş', cash: 'Naqd', card: 'Kartaga', checking: 'Tekşirilmoqda',
    next: { new: 'Tayyorlaşni boşlaş', preparing: 'Tayyor deb belgilaş', ready: 'Berildi' },
    selected: 'tanlandi', clear: 'Tozalaş', showing: (a, b) => `${b} ta buyurtmadan ${a} ta`, today: 'Bugun',
    hello: 'Salom, Jaxa', sample: 'NAMUNA', sum: "so'm", items: 'ta tovar', role: 'Egasi',
  },
}[L];

const P = {
  shampoo: { qq: 'Carbon Cedar Shampun', uz: 'Carbon Cedar Şampun', price: 95000 },
  pomade: { qq: 'Matte Clay Pomada', uz: 'Matte Clay Pomada', price: 85000 },
  oil: { qq: 'Atelier Saqal Eliksiri', uz: 'Atelier Soqol Eliksiri', price: 115000 },
  parfum: { qq: 'Noir Bergamot EDP', uz: 'Noir Bergamot EDP', price: 255000 },
};
const ORDERS = [
  { n: 'JB-00014', who: 'Mijoz A.', time: '14:32', st: 'new', m: 'delivery', pay: 'card', ps: 'checking', items: [['shampoo', 1], ['pomade', 1]] },
  { n: 'JB-00013', who: 'Mijoz B.', time: '13:05', st: 'new', m: 'pickup', pay: 'cash', items: [['oil', 1]] },
  { n: 'JB-00012', who: 'Mijoz C.', time: '11:48', st: 'preparing', m: 'pickup', pay: 'cash', items: [['parfum', 1]] },
  { n: 'JB-00011', who: 'Mijoz D.', time: '10:20', st: 'ready', m: 'delivery', pay: 'cash', items: [['shampoo', 2]] },
  { n: 'JB-00010', who: 'Mijoz E.', time: '09:41', st: 'delivered', m: 'pickup', pay: 'cash', items: [['pomade', 1], ['oil', 1]] },
  { n: 'JB-00009', who: 'Mijoz F.', time: '09:02', st: 'cancelled', m: 'delivery', pay: 'cash', items: [['shampoo', 1]] },
];
const total = (o) => o.items.reduce((s, [k, q]) => s + P[k].price * q, 0);
const money = (v) => `${v.toLocaleString('ru-RU').replace(/ /g, ' ')} ${T.sum}`;
const first = (o) => P[o.items[0][0]][L] + (o.items.length > 1 ? ` +${o.items.length - 1}` : '');

// --- tiny DOM helper: text only (textContent), never innerHTML
function h(tag, attrs = {}, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === 'class') el.className = v;
    else if (k === 'text') el.textContent = v;
    else if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, v);
  }
  for (const kid of kids.flat()) if (kid != null) el.append(kid instanceof Node ? kid : document.createTextNode(kid));
  return el;
}
const ICON = {
  orders: 'M4 6h16M4 12h16M4 18h10', catalog: 'M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z',
  masters: 'M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4 21c1-4 4-6 8-6s7 2 8 6', settings: 'M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM19 12l2-1-2-4-2 1-2-1-1-2h-4l-1 2-2 1-2-1-2 4 2 1v0l-2 1 2 4 2-1 2 1 1 2h4l1-2 2-1 2 1 2-4z',
  more: 'M5 12h.01M12 12h.01M19 12h.01', search: 'M11 18a7 7 0 1 0 0-14 7 7 0 0 0 0 14zM21 21l-5-5',
};
function icon(name) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', '0 0 24 24'); svg.setAttribute('aria-hidden', 'true'); svg.classList.add('ico');
  const p = document.createElementNS('http://www.w3.org/2000/svg', 'path');
  p.setAttribute('d', ICON[name]); svg.append(p);
  return svg;
}
const badge = (st) => h('span', { class: `badge st-${st}`, text: T[st] });
function tabbar() {
  return h('nav', { class: 'tabbar', 'aria-label': 'Admin' },
    ['orders', 'catalog', 'masters', 'settings', 'more'].map((k, i) =>
      h('button', { class: `tab${i === 0 ? ' on' : ''}`, type: 'button', 'aria-current': i === 0 ? 'page' : 'false' },
        icon(k), h('span', { text: T[k] }), k === 'orders' ? h('i', { class: 'dot', text: '2' }) : null)));
}
const sampleTag = () => h('span', { class: 'sample', text: T.sample });

// ---------------------------------------------------------------- A: GeoSales-style (tabs, search, select + bulk bar)
function variantA() {
  let tab = 'open';
  const sel = new Set(['JB-00013']);
  const tabs = ['all', 'open', 'new', 'ready', 'delivered'];
  const list = h('div', { class: 'a-list' });
  const bulk = h('div', { class: 'a-bulk' });
  const foot = h('p', { class: 'a-foot' });
  const tabRow = h('div', { class: 'a-tabs', role: 'tablist' });
  function match(o) {
    if (tab === 'all') return true;
    if (tab === 'open') return ['new', 'preparing', 'ready'].includes(o.st);
    return o.st === tab;
  }
  function draw() {
    tabRow.replaceChildren(...tabs.map((k) => h('button', {
      class: `a-tab${k === tab ? ' on' : ''}`, role: 'tab', 'aria-selected': String(k === tab), type: 'button',
      onclick: () => { tab = k; draw(); } }, T[k])));
    const rows = ORDERS.filter(match);
    list.replaceChildren(...rows.map((o) => h('article', { class: `a-card${sel.has(o.n) ? ' sel' : ''}` },
      h('button', { class: 'a-check', type: 'button', 'aria-pressed': String(sel.has(o.n)), 'aria-label': o.n,
        onclick: () => { sel.has(o.n) ? sel.delete(o.n) : sel.add(o.n); draw(); } }, h('span')),
      h('div', { class: 'a-main' },
        h('div', { class: 'a-top' }, h('span', { class: 'mono', text: o.n }), badge(o.st)),
        h('p', { class: 'a-item', text: first(o) }),
        h('p', { class: 'a-meta', text: `${o.who} · ${T[o.m]} · ${o.time}` })),
      h('strong', { class: 'a-sum', text: money(total(o)) }))));
    bulk.hidden = sel.size === 0;
    bulk.replaceChildren(h('span', { class: 'a-count', text: String(sel.size) }), h('span', { text: T.selected }),
      h('button', { class: 'a-link', type: 'button', onclick: () => { sel.clear(); draw(); } }, T.clear),
      h('button', { class: 'btn-ice', type: 'button' }, T.next.new));
    const done = ORDERS.filter((o) => o.st === 'delivered').length;
    foot.textContent = `${T.showing(rows.length, ORDERS.length)} · ${done} ${T.delivered.toLowerCase()}`;
  }
  draw();
  return [
    h('header', { class: 'a-head' }, h('span', { class: 'a-dot' }), h('span', { class: 'brand', text: 'Jaxa Barber' }),
      h('span', { class: 'role', text: T.role }), sampleTag()),
    h('h1', { class: 'a-title', text: T.orders }),
    tabRow,
    h('label', { class: 'a-search' }, icon('search'), h('input', { type: 'search', placeholder: T.search, inputmode: 'search' })),
    bulk, list, foot, tabbar(),
  ];
}

// ---------------------------------------------------------------- B: status tiles + one big "next step" button per card
function variantB() {
  let filter = 'new';
  const tiles = h('div', { class: 'b-tiles' });
  const list = h('div', { class: 'b-list' });
  function draw() {
    tiles.replaceChildren(...['new', 'preparing', 'ready'].map((k) => h('button', {
      class: `b-tile st-${k}${filter === k ? ' on' : ''}`, type: 'button', onclick: () => { filter = k; draw(); } },
      h('strong', { text: String(ORDERS.filter((o) => o.st === k).length) }), h('span', { text: T[k] }))));
    list.replaceChildren(...ORDERS.filter((o) => o.st === filter).map((o) => h('article', { class: 'b-card' },
      h('div', { class: 'b-row' }, h('span', { class: 'mono', text: o.n }), h('span', { class: 'b-time', text: o.time })),
      h('p', { class: 'b-who', text: o.who }),
      h('ul', { class: 'b-items' }, o.items.map(([k, q]) => h('li', {},
        h('span', { text: P[k][L] }), h('span', { class: 'b-q', text: `× ${q}` })))),
      h('div', { class: 'b-row b-chips' }, h('span', { class: 'chip', text: T[o.m] }),
        h('span', { class: `chip${o.ps === 'checking' ? ' warn' : ''}`, text: o.ps === 'checking' ? `${T.card} · ${T.checking}` : T[o.pay] }),
        h('strong', { class: 'b-sum', text: money(total(o)) })),
      h('button', { class: 'btn-ice big', type: 'button' }, T.next[o.st]))));
  }
  draw();
  return [
    h('header', { class: 'b-head' }, h('div', {}, h('p', { class: 'b-hello', text: T.hello }),
      h('h1', { class: 'b-title', text: T.orders })), sampleTag()),
    tiles, list, tabbar(),
  ];
}

// ---------------------------------------------------------------- C: inbox list (status stripe, chips, compact)
function variantC() {
  let chip = 'all';
  const chips = h('div', { class: 'c-chips' });
  const list = h('div', { class: 'c-list' });
  function draw() {
    chips.replaceChildren(...['all', 'new', 'preparing', 'ready', 'delivered', 'cancelled'].map((k) => h('button', {
      class: `c-chip${chip === k ? ' on' : ''}`, type: 'button', onclick: () => { chip = k; draw(); } },
      T[k], k === 'all' ? null : h('b', { text: String(ORDERS.filter((o) => o.st === k).length) }))));
    const rows = ORDERS.filter((o) => chip === 'all' || o.st === chip);
    list.replaceChildren(h('p', { class: 'c-day', text: T.today }), ...rows.map((o) => h('button', {
      class: `c-row st-${o.st}`, type: 'button' },
      h('span', { class: 'c-stripe' }),
      h('span', { class: 'c-body' },
        h('span', { class: 'c-line' }, h('span', { class: 'c-who', text: o.who }), h('span', { class: 'c-time', text: o.time })),
        h('span', { class: 'c-line' }, h('span', { class: 'c-item', text: first(o) }), h('span', { class: 'c-sum', text: money(total(o)) })),
        h('span', { class: 'c-line' }, h('span', { class: 'mono small', text: o.n }), badge(o.st))))));
  }
  draw();
  return [
    h('header', { class: 'c-head' }, h('h1', { class: 'c-title', text: T.orders }), sampleTag(),
      h('button', { class: 'c-search', type: 'button', 'aria-label': T.search }, icon('search'))),
    chips, list, tabbar(),
  ];
}

const app = document.getElementById('app');
app.replaceChildren(...({ a: variantA, b: variantB, c: variantC }[V])());
