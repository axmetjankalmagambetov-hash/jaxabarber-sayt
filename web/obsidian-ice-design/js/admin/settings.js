/**
 * Admin settings (stage 7, owner only): salon, delivery, card transfer, staff, low-stock warning, legal facts.
 * Each section saves on its own (PUT /api/admin/settings/{key} merges the sent fields). Staff are picked from people who
 * logged in to the site in the last 7 days; removing = deactivating; the last owner cannot be removed.
 */
import { h, requestJson } from '../account.js';
import { SET } from './i18n.js';

const LANGS2 = ['qq', 'uz', 'ru', 'en'];
const api = {
  all: () => requestJson('GET', '/api/admin/settings'),
  put: (key, body) => requestJson('PUT', `/api/admin/settings/${key}`, body),
  staff: () => requestJson('GET', '/api/admin/staff'),
  candidates: () => requestJson('GET', '/api/admin/staff/candidates'),
  addStaff: (body) => requestJson('POST', '/api/admin/staff', body),
  patchStaff: (id, body) => requestJson('PATCH', `/api/admin/staff/${id}`, body),
  removeStaff: (id) => requestJson('DELETE', `/api/admin/staff/${id}`, {}),
  masters: () => requestJson('GET', '/api/admin/masters'),
};

/** deps: { app, t, lang(), icon(name), toast(msg, bad) } */
export function createSettings(deps) {
  const st = { data: null, staff: null, masters: [] };
  const s = () => SET[deps.lang()];

  async function load() {
    const [a, b, c] = await Promise.all([api.all(), api.staff(), api.masters()]);
    if (!a.ok || !b.ok) { deps.toast(deps.t().netError, true); return; }
    st.data = a.data;
    st.staff = b.data.items;
    st.masters = c.ok ? c.data.items : [];
  }

  async function render() {
    paint();
    await load();
    paint();
  }

  function field(label, control, hint) {
    const err = h('span', { class: 'f-err', hidden: true });
    return { el: h('label', { class: 'field' }, h('span', { class: 'f-label', text: label }), control, hint ? h('span', { class: 'f-hint', text: hint }) : null, err), err };
  }
  function input(value, mode) {
    const el = h('input', { inputmode: mode || null, autocomplete: 'off' });
    el.value = value == null ? '' : String(value);
    return el;
  }
  function toggle(label, checked) {
    const box = h('input', { type: 'checkbox' });
    box.checked = Boolean(checked);
    return { box, el: h('label', { class: 'toggle' }, box, h('span', { text: label })) };
  }

  /** One section: fields = [[key, kind]] kind text | money | int | bool | i18n | phone. */
  function section(key, title, fields, extra) {
    const x = s();
    const cur = st.data[key] || {};
    const getters = {};
    const errs = {};
    const els = fields.map(([f, kind, hint]) => {
      if (kind === 'bool') {
        const t = toggle(x.f[f], cur[f] !== false);
        getters[f] = () => t.box.checked;
        return t.el;
      }
      if (kind === 'i18n') {
        const val = cur[f] || {};
        const ins = Object.fromEntries(LANGS2.map((l) => [l, input(val[l])]));
        getters[f] = () => {
          const out = Object.fromEntries(LANGS2.map((l) => [l, ins[l].value.trim()]));
          return Object.values(out).some(Boolean) ? out : null;
        };
        const { el, err } = field(x.f[f], h('span', { class: 'i18n' }, LANGS2.map((l) => h('span', { class: 'lang-row' }, h('span', { class: 'lang-tag', text: l }), ins[l]))));
        errs[f] = err;
        return el;
      }
      const num = kind === 'money' || kind === 'int';
      const el = input(cur[f], num ? 'numeric' : kind === 'phone' ? 'tel' : null);
      if (num) el.addEventListener('input', () => { el.value = el.value.replace(/\D/g, ''); });
      getters[f] = () => {
        const v = el.value.trim();
        if (num) return v === '' ? null : Number(v);
        return v === '' ? null : v;
      };
      const w = field(x.f[f], el, hint ? x.hint[hint] : null);
      errs[f] = w.err;
      return w.el;
    });
    const btn = h('button', { type: 'submit', class: 'btn btn-ice btn-full', text: x.save });
    const form = h('form', { class: 'cat-form set-block' }, h('h2', { class: 'set-title', text: title }), els, extra || null, btn);
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      for (const el of Object.values(errs)) el.hidden = true;
      const body = Object.fromEntries(Object.entries(getters).map(([f, g]) => [f, g()]));
      btn.disabled = true;
      const r = await api.put(key, body);
      btn.disabled = false;
      if (r.ok && r.data) { st.data[key] = r.data; deps.toast(x.saved); return; }
      if (r.status === 422 && r.data && r.data.fields) return showErrors(errs, r.data.fields);
      deps.toast(deps.t().netError, true);
    });
    return form;
  }

  function showErrors(errs, fields) {
    const x = s();
    for (const [f, code] of Object.entries(fields)) {
      if (errs[f]) { errs[f].textContent = x.err[code] || code; errs[f].hidden = false; } else deps.toast(`${f}: ${x.err[code] || code}`, true);
    }
  }

  function cardSection() {
    const x = s();
    const card = st.data.payment_card;
    const on = toggle(x.f.cardOn, Boolean(card));
    const num = input(card ? card.number.replace(/(\d{4})(?=\d)/g, '$1 ') : '', 'numeric');
    num.addEventListener('input', () => { num.value = num.value.replace(/\D/g, '').slice(0, 16).replace(/(\d{4})(?=\d)/g, '$1 '); });
    const holder = input(card ? card.holder : '');
    const fNum = field(x.f.number, num);
    const fHolder = field(x.f.holder, holder);
    const fields = h('div', { class: 'set-sub' }, fNum.el, fHolder.el);
    const sync = () => { fields.hidden = !on.box.checked; };
    on.box.addEventListener('change', sync);
    sync();
    const btn = h('button', { type: 'submit', class: 'btn btn-ice btn-full', text: x.save });
    const form = h('form', { class: 'cat-form set-block' }, h('h2', { class: 'set-title', text: x.card }), on.el,
      h('span', { class: 'f-hint', text: x.hint.cardOff }), fields, btn);
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      fNum.err.hidden = true; fHolder.err.hidden = true;
      const body = { card: on.box.checked ? { number: num.value, holder: holder.value.trim() } : null };
      btn.disabled = true;
      const r = await api.put('payment_card', body);
      btn.disabled = false;
      if (r.ok && r.data) { st.data.payment_card = r.data.card; deps.toast(x.saved); return; }
      if (r.status === 422 && r.data && r.data.fields) return showErrors({ number: fNum.err, holder: fHolder.err }, r.data.fields);
      deps.toast(deps.t().netError, true);
    });
    return form;
  }

  function masterName(id) { return (st.masters.find((m) => m.id === id) || {}).name || ''; }

  function staffSection() {
    const x = s();
    const rows = st.staff.map((p) => h('div', { class: `row${p.active ? '' : ' st-cancelled'}` },
      h('button', { type: 'button', class: 'open', onclick: () => staffSheet(p) },
        h('span', { class: 'body' },
          h('span', { class: 'line' }, h('span', { class: 'who', text: p.name }),
            h('span', { class: 'tags' }, h('span', { class: `badge ${p.active ? 'st-ready' : 'st-cancelled'}`, text: p.active ? x.roles[p.role] : x.inactive }))),
          p.role === 'master' ? h('span', { class: 'item', text: masterName(p.masterId) }) : null))));
    return h('div', { class: 'set-block' }, h('h2', { class: 'set-title', text: x.staff }), rows,
      h('button', { type: 'button', class: 'btn btn-full add-staff', onclick: addStaffSheet }, '+ ', x.addStaff));
  }

  function roleControls(role, masterId) {
    const x = s();
    const sel = h('select', { 'aria-label': x.role });
    for (const r of ['owner', 'manager', 'master']) sel.append(h('option', { value: r, text: x.roles[r] }));
    sel.value = role || 'manager';
    const ms = h('select', { 'aria-label': x.masterOf });
    ms.append(h('option', { value: '', text: x.choose }));
    for (const m of st.masters) ms.append(h('option', { value: String(m.id), text: m.name }));
    ms.value = masterId ? String(masterId) : '';
    const fRole = field(x.role, sel);
    const fMaster = field(x.masterOf, ms);
    const sync = () => { fMaster.el.hidden = sel.value !== 'master'; };
    sel.addEventListener('change', sync);
    sync();
    return { els: [fRole.el, fMaster.el], value: () => ({ role: sel.value, masterId: sel.value === 'master' ? Number(ms.value) || null : null }),
      errs: { role: fRole.err, masterId: fMaster.err } };
  }

  function sheet(title, body) {
    document.querySelector('.sheet-bg')?.remove();
    const close = () => { bg.remove(); document.body.classList.remove('locked'); };
    const box = h('div', { class: 'sheet', role: 'dialog', 'aria-modal': 'true', 'aria-label': title }, h('div', { class: 'grab' }),
      h('div', { class: 'sheet-head' }, h('strong', { class: 'sheet-title', text: title }),
        h('button', { type: 'button', class: 'icon-btn', 'aria-label': deps.t().close, onclick: () => close() }, deps.icon('close'))), body);
    const bg = h('div', { class: 'sheet-bg', onclick: (e) => { if (e.target === bg) close(); } }, box);
    document.body.append(bg);
    document.body.classList.add('locked');
    return close;
  }

  function staffSheet(p) {
    const x = s();
    const rc = roleControls(p.role, p.masterId);
    const save = h('button', { type: 'submit', class: 'btn btn-ice btn-full', text: x.save });
    const form = h('form', { class: 'cat-form' }, rc.els, h('div', { class: 'actions' }, save,
      p.active ? h('button', { type: 'button', class: 'btn btn-danger btn-full', text: x.remove, onclick: remove }) : null));
    const close = sheet(p.name, form);
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const body = { ...rc.value(), active: true, updatedAt: p.updatedAt };
      const r = await api.patchStaff(p.id, body);
      done(r, rc.errs);
    });
    async function remove() {
      if (!window.confirm(x.removeAsk)) return;
      done(await api.removeStaff(p.id), {});
    }
    async function done(r, errs) {
      if (r.ok) { deps.toast(x.saved); close(); await render(); return; }
      if (r.status === 409 && r.data && r.data.error === 'last_owner') return deps.toast(x.lastOwner, true);
      if (r.status === 409) { deps.toast(deps.t().stale, true); close(); await render(); return; }
      if (r.status === 422 && r.data && r.data.fields) return showErrors(errs, r.data.fields);
      deps.toast(deps.t().netError, true);
    }
  }

  async function addStaffSheet() {
    const x = s();
    const r = await api.candidates();
    if (!r.ok || !r.data) return deps.toast(deps.t().netError, true);
    const list = r.data.items;
    let picked = null;
    const rc = roleControls('manager', null);
    const save = h('button', { type: 'submit', class: 'btn btn-ice btn-full', text: x.addStaff, disabled: true });
    const people = h('div', { class: 'pick-list', role: 'radiogroup', 'aria-label': x.candidates }, list.map((c) => {
      const b = h('button', { type: 'button', class: 'pick', role: 'radio', 'aria-checked': 'false',
        onclick: () => { picked = c.customerId; for (const el of people.children) el.setAttribute('aria-checked', String(el === b)); save.disabled = false; } },
      h('span', { class: 'who', text: c.name || '—' }), h('span', { class: 'mono', text: c.phoneMasked || '' }));
      return b;
    }));
    const form = h('form', { class: 'cat-form' }, h('p', { class: 'f-label', text: x.candidates }),
      list.length ? people : h('p', { class: 'muted', text: x.noCandidates }), list.length ? rc.els : null, list.length ? save : null);
    const close = sheet(x.addStaff, form);
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      if (!picked) return;
      const res = await api.addStaff({ customerId: picked, ...rc.value() });
      if (res.ok) { deps.toast(x.saved); close(); await render(); return; }
      if (res.status === 409) return deps.toast(x.already, true);
      if (res.status === 422 && res.data && res.data.fields) return showErrors(rc.errs, res.data.fields);
      deps.toast(deps.t().netError, true);
    });
  }

  function paint() {
    const x = s();
    const head = h('div', { class: 'head' }, h('h1', { class: 'title', text: deps.t().settings }));
    if (!st.data) { deps.app.replaceChildren(head, h('div', { class: 'skeleton' }), h('div', { class: 'skeleton' })); return; }
    deps.app.replaceChildren(head,
      section('salon', x.salon, [['name', 'text'], ['address', 'i18n'], ['hours', 'text'], ['phone', 'phone'], ['instagram', 'text'],
        ['booking_url', 'text'], ['shop_url', 'text']]),
      section('delivery', x.delivery, [['enabled', 'bool'], ['fee', 'money', 'fee'], ['free_threshold', 'money']]),
      cardSection(),
      staffSection(),
      section('low_stock_threshold', x.stock, [['value', 'int']]),
      section('legal', x.legal, [['businessName', 'text'], ['ownerForm', 'text'], ['address', 'text'], ['taxId', 'text'], ['phone', 'phone']]));
  }

  return { render, close: () => { document.querySelector('.sheet-bg')?.remove(); document.body.classList.remove('locked'); } };
}
