/**
 * Reviews with "Details | Reviews" tabs: products (stage 6A, his variant C) and masters (stage 6B, his variant A).
 * Built with createElement + textContent only. Reviews start empty: no sample reviews are shown.
 */
import { api, fill, h } from './account.js';

function stars(n) {
  const k = Math.max(0, Math.min(5, Math.round(n)));
  return '★'.repeat(k) + '☆'.repeat(5 - k);
}

/**
 * deps: { pane, tabInfo, tabReviews, infoPane, t: () => strings, loggedIn: () => bool, openLogin(), showToast(msg),
 *         target?: 'product' | 'master', idPrefix?: 'rv' }   (master texts override from strings.reviews.master)
 */
export function createReviews(deps) {
  const target = deps.target === 'master' ? 'master' : 'product';
  const id = deps.idPrefix || 'rv';
  const st = { slug: null, data: null, tab: 'info', rating: 0, busy: false, failed: false };
  const s = () => {
    const x = deps.t().reviews;
    return target === 'master' ? { ...x, ...x.master } : x;
  };

  function setTab(tab) {
    st.tab = tab;
    const info = tab === 'info';
    deps.tabInfo.classList.toggle('is-on', info);
    deps.tabReviews.classList.toggle('is-on', !info);
    deps.tabInfo.setAttribute('aria-selected', info ? 'true' : 'false');
    deps.tabReviews.setAttribute('aria-selected', info ? 'false' : 'true');
    deps.infoPane.hidden = !info;
    deps.pane.hidden = info;
    if (!info) render();
  }

  function labels() {
    const x = s();
    deps.tabInfo.textContent = x.tabInfo;
    deps.tabReviews.textContent = st.data && st.data.count ? `${x.tabReviews} (${st.data.count})` : x.tabReviews;
  }

  async function load(slug) {
    st.slug = slug;
    st.data = null;
    st.failed = false;
    st.rating = 0;
    labels();
    const r = await api.reviews(slug, target);
    if (st.slug !== slug) return;
    if (r.ok && r.data && Array.isArray(r.data.reviews)) st.data = r.data;
    else st.failed = true;
    labels();
    if (st.tab === 'reviews') render();
  }

  function summary(d) {
    const x = s();
    return h('div', { class: 'rv-sum' }, h('span', { class: 'rv-big tabular-num', text: d.average.toFixed(1) }),
      h('div', {}, h('div', { class: 'rv-stars', 'aria-label': fill(x.starAria, d.average.toFixed(1)), text: stars(d.average) }),
        h('small', { class: 'acc-mut', text: fill(x.count, d.count) })));
  }

  function card(rv) {
    const date = rv.date ? rv.date.split('-').reverse().join('.') : '';
    return h('div', { class: 'rv-card' },
      h('div', { class: 'rv-card-r' }, h('b', { text: rv.name }), h('small', { class: 'acc-mut', text: date })),
      h('div', { class: 'rv-stars', 'aria-label': fill(s().starAria, rv.rating), text: stars(rv.rating) }),
      rv.text ? h('div', { class: 'rv-text', text: rv.text }) : null,
      rv.reply ? h('div', { class: 'rv-reply' }, h('b', { text: 'Jaxa Barber: ' }), rv.reply) : null);
  }

  function form() {
    const x = s();
    const msg = h('p', { class: 'acc-msg', role: 'alert' });
    msg.hidden = true;
    const pick = h('div', { class: 'rv-pick', role: 'radiogroup', 'aria-label': x.yourRating });
    for (let i = 1; i <= 5; i++) {
      pick.append(h('button', { type: 'button', role: 'radio', class: `rv-star${i <= st.rating ? ' is-on' : ''}`,
        'aria-checked': i === st.rating ? 'true' : 'false', 'aria-label': fill(x.starAria, i), 'data-rv-star': i, text: '★',
        onclick: () => { st.rating = i; render(); } }));
    }
    const area = h('textarea', { id: `${id}-text`, class: 'acc-input rv-area', maxlength: '1000', placeholder: x.textPlaceholder,
      'aria-label': x.textPlaceholder });
    const el = h('form', { id: `${id}-form`, class: 'acc-form', novalidate: true },
      h('p', { class: 'acc-label', text: x.yourRating }), pick, area, msg,
      h('button', { type: 'submit', class: 'pill-cta pill-cta-primary pill-cta-full', text: x.send }));
    el.addEventListener('submit', async (e) => {
      e.preventDefault();
      if (st.busy) return;
      if (!st.rating) { msg.textContent = x.pickRating; msg.hidden = false; return; }
      st.busy = true;
      const slug = st.slug;
      const r = await api.postReview(slug, st.rating, area.value.trim(), target);
      st.busy = false;
      if (r.ok) {
        deps.showToast(x.sent);
        await load(slug);
        return;
      }
      msg.textContent = r.status === 409 ? x.reviewed : r.status === 403 ? x.notEligible
        : r.status === 503 ? x.checkFailed : x.error;
      msg.hidden = false;
    });
    return el;
  }

  function render() {
    const x = s();
    labels();
    deps.pane.replaceChildren();
    if (st.failed) return deps.pane.append(h('p', { class: 'acc-empty', text: x.loadError }));
    const d = st.data;
    if (!d) return;
    if (d.count) deps.pane.append(summary(d), ...d.reviews.map(card));
    else deps.pane.append(h('p', { class: 'acc-empty', text: x.empty }));
    if (!deps.loggedIn()) {
      deps.pane.append(h('div', { class: 'rv-note' }, h('span', { text: x.loginToReview }),
        h('button', { type: 'button', class: 'pill-cta pill-cta-ghost', id: `${id}-login`, text: x.loginBtn, onclick: deps.openLogin })));
    } else if (d.mine && d.mine.canReview) {
      deps.pane.append(form());
    } else if (d.mine && d.mine.checkFailed) {
      deps.pane.append(h('p', { class: 'acc-mut rv-note', text: x.checkFailed }));
    } else if (d.mine && d.mine.reviewed) {
      deps.pane.append(h('p', { class: 'acc-mut rv-note', text: x.reviewed }));
    } else if (d.count) {
      deps.pane.append(h('p', { class: 'acc-mut rv-note', text: x.notEligible }));
    }
  }

  deps.tabInfo.addEventListener('click', () => setTab('info'));
  deps.tabReviews.addEventListener('click', () => setTab('reviews'));

  return {
    open(slug) { setTab('info'); load(slug); },
    reload() { if (st.slug) load(st.slug); },
    render() { labels(); if (st.tab === 'reviews') render(); },
  };
}
