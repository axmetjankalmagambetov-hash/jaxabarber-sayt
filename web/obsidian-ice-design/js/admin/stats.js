/**
 * Admin statistics (stage 7 part B; owner and manager). GET /api/admin/stats?range=day|week|month (Tashkent calendar).
 * One bar chart (revenue over time, one series = one hue, no legend), number tiles and three short lists.
 * Variants for the owner's pick: ?v=a (tiles first) | ?v=b (one big revenue number + chart, small numbers in a row).
 */
import { h, requestJson } from '../account.js';
import { STATS } from './i18n.js';

const RANGES = ['day', 'week', 'month'];

/** deps: { app, t, lang(), money(n), title(i18n), toast(msg, bad) } */
export function createStats(deps) {
  const st = { range: 'day', data: null, pick: null, table: false, seq: 0 };
  const s = () => STATS[deps.lang()];
  const variant = () => (new URLSearchParams(location.search).get('v') === 'b' ? 'b' : 'a');

  async function load() {
    const seq = ++st.seq;
    const r = await requestJson('GET', `/api/admin/stats?range=${st.range}`);
    if (seq !== st.seq) return;
    if (!r.ok) { deps.toast(deps.t().netError, true); return; }
    st.data = r.data;
    st.pick = null;
    paint();
  }

  function render() {
    paint();
    load();
  }

  function rangeChips() {
    return h('div', { class: 'chips', role: 'group' }, ...RANGES.map((x) => h('button', {
      type: 'button', class: `chip${st.range === x ? ' on' : ''}`, 'aria-pressed': String(st.range === x), text: s()[x],
      onclick: () => { if (st.range === x) return; st.range = x; st.data = null; render(); },
    })));
  }

  function label(raw) {
    if (/^\d{2}$/.test(raw)) return `${raw}:00`;
    const [, mo, d] = raw.split('-');
    return `${d}.${mo}`;
  }
  function tick(raw, i, n) {
    if (/^\d{2}$/.test(raw)) return i % 6 === 0 ? raw : '';
    if (n <= 7) return raw.slice(8);
    return i === 0 || (i + 1) % 5 === 0 ? String(Number(raw.slice(8))) : '';
  }

  function chart(d) {
    const x = s();
    const max = Math.max(...d.series.map((p) => p.revenue), 0);
    const picked = st.pick !== null ? d.series[st.pick] : null;
    const readout = h('p', { class: 'chart-read', 'aria-live': 'polite' },
      picked ? h('b', { text: deps.money(picked.revenue) }) : null,
      h('span', { class: 'muted', text: picked ? ` · ${label(picked.label)}` : x.chart }));
    const bars = h('div', { class: 'bars', style: `--n:${d.series.length}` }, ...d.series.map((p, i) => {
      const pct = max ? Math.max(p.revenue ? 3 : 0, Math.round((p.revenue / max) * 100)) : 0;
      return h('button', {
        type: 'button', class: `bar${st.pick === i ? ' on' : ''}`, 'aria-label': `${label(p.label)}: ${deps.money(p.revenue)}`,
        onclick: () => { st.pick = st.pick === i ? null : i; paint(); },
      }, h('i', { style: `height:${pct}%` }));
    }));
    const ticks = h('div', { class: 'ticks', style: `--n:${d.series.length}`, 'aria-hidden': 'true' },
      ...d.series.map((p, i) => h('span', { text: tick(p.label, i, d.series.length) })));
    const table = st.table ? h('table', { class: 'stat-table' },
      h('thead', {}, h('tr', {}, h('th', { text: x.time }), h('th', { text: x.sumCol }))),
      h('tbody', {}, ...d.series.filter((p) => p.revenue).map((p) => h('tr', {},
        h('td', { text: label(p.label) }), h('td', { text: deps.money(p.revenue) }))))) : null;
    return h('section', { class: 'stat-card' }, readout, max ? bars : h('p', { class: 'muted', text: x.none }), max ? ticks : null,
      max ? h('button', { type: 'button', class: 'link-btn', 'aria-expanded': String(st.table), text: x.table,
        onclick: () => { st.table = !st.table; paint(); } }) : null, table);
  }

  function tile(name, value, note) {
    return h('div', { class: 'tile' }, h('span', { class: 'tile-k', text: name }), h('b', { class: 'tile-v', text: value }),
      note ? h('span', { class: 'tile-n', text: note }) : null);
  }

  function list(head, rows) {
    return h('section', { class: 'stat-card' }, h('h2', { class: 'stat-h', text: head }),
      rows.length ? h('ol', { class: 'stat-list' }, ...rows.map(([a, b, warn]) => h('li', {},
        h('span', { text: a }), h('b', { class: warn ? 'warn' : '', text: b })))) : h('p', { class: 'muted', text: s().none }));
  }

  function lists(d) {
    const x = s();
    return [
      list(x.top, d.topProducts.map((p) => [deps.title(p.title), `${p.qty} ${x.pcs}`])),
      list(x.low, d.lowStock.map((p) => [deps.title(p.title), `${p.stock} ${x.left}`, true])),
      list(x.clicks, d.bookingClicks.map((c) => [c.master || x.general, String(c.count)])),
    ];
  }

  function paint() {
    const x = s();
    const d = st.data;
    const parts = [h('div', { class: 'head' }, h('h1', { class: 'title', text: deps.t().stats })), rangeChips()];
    if (!d) {
      parts.push(h('div', { class: 'skeleton' }), h('div', { class: 'skeleton tall' }), h('div', { class: 'skeleton' }));
    } else if (variant() === 'a') {
      const o = d.orders;
      parts.push(h('div', { class: 'tiles' },
        tile(x.revenue, deps.money(d.revenue), x.revenueNote),
        tile(x.orders, String(o.total), o.cancelled ? `${o.cancelled} ${x.cancelledN}` : null),
        tile(x.average, deps.money(d.averageOrder)),
        tile(x.views, String(d.pageViews), d.courseApplications ? `${x.leads}: ${d.courseApplications}` : null)),
      chart(d), ...lists(d));
    } else {
      const o = d.orders;
      parts.push(h('section', { class: 'hero' }, h('span', { class: 'tile-k', text: x.revenue }),
        h('b', { class: 'hero-v', text: deps.money(d.revenue) }), h('span', { class: 'tile-n', text: x.revenueNote })),
      chart(d),
      h('div', { class: 'mini' },
        tile(x.orders, String(o.total)), tile(x.average, deps.money(d.averageOrder)), tile(x.views, String(d.pageViews))),
      ...lists(d));
    }
    deps.app.replaceChildren(...parts);
  }

  return { render, close() { st.seq++; } };
}
