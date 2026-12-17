/**
 * Admin catalog screen (stage 7): products, bundles, courses, categories.
 * Same look as the orders screen (owner's pick C). Saves send only changed fields + updatedAt (409 stale = reload).
 * Deactivate = hidden from the site, never deleted. Images come in part A3 (media upload).
 */
import { h, requestJson } from '../account.js';
import { CAT } from './i18n.js';
import { STRINGS } from '../../data/i18n.js';
import { photoField } from './photo.js';
import { productMedia } from './product-media.js';

const LOW_STOCK = 3;
const OTHER = ['ru', 'en'];

/* field specs: type i18n | long | money | int | text | bool | category | kind | slug | items | photo */
const SPEC = {
  products: [['name', 'i18n', true], ['image', 'photo'], ['price', 'money', true], ['oldPrice', 'money'], ['stockCount', 'int'],
    ['categoryId', 'category', true], ['volume', 'text'], ['description', 'long'], ['notes', 'i18n'], ['active', 'bool'],
    ['sample', 'bool', false, 'owner'], ['slug', 'slug', true]],
  bundles: [['title', 'i18n', true], ['items', 'items', true], ['discountPct', 'int'], ['subtitle', 'long'], ['active', 'bool'],
    ['sample', 'bool', false, 'owner'], ['slug', 'slug', true]],
  courses: [['title', 'i18n', true], ['cover', 'photo'], ['price', 'money', true], ['oldPrice', 'money'], ['lessonsCount', 'int'], ['duration', 'i18n'],
    ['level', 'i18n'], ['format', 'i18n'], ['description', 'long'], ['certificate', 'bool'], ['active', 'bool'],
    ['sample', 'bool', false, 'owner'], ['slug', 'slug', true]],
  categories: [['kind', 'kind', true], ['name', 'i18n'], ['active', 'bool'], ['slug', 'slug', true]],
  masters: [['name', 'text', true], ['avatar', 'photo'], ['role', 'i18n'], ['experienceYears', 'int'], ['schedule', 'text'], ['startingPrice', 'money'],
    ['bio', 'long'], ['monogram', 'text'], ['rating', 'decimal', false, 'owner'], ['botSlug', 'text', false, 'owner'],
    ['active', 'bool', false, 'staff'], ['sample', 'bool', false, 'owner'], ['slug', 'slug', true]],
  services: [['masterId', 'master', true, 'staff'], ['name', 'i18n', true], ['price', 'money', true], ['minutes', 'int', true],
    ['active', 'bool']],
  works: [['title', 'i18n', true], ['image', 'photo'], ['masterId', 'master', false, 'staff'], ['categoryId', 'category', true], ['durationMin', 'int'],
    ['description', 'long'], ['active', 'bool'], ['sample', 'bool', false, 'owner'], ['slug', 'slug', true]],
};
const CAT_KIND = { products: 'product', works: 'work' };
const NAME_KEY = { products: 'name', bundles: 'title', courses: 'title', categories: 'name', masters: 'name', services: 'name', works: 'title' };

const api = {
  list: (kind) => requestJson('GET', `/api/admin/${kind}`),
  create: (kind, body) => requestJson('POST', `/api/admin/${kind}`, body),
  patch: (kind, id, body) => requestJson('PATCH', `/api/admin/${kind}/${id}`, body),
  off: (kind, id) => requestJson('DELETE', `/api/admin/${kind}/${id}`, {}),
};

function slugify(text) {
  const map = { ǵ: 'g', ğ: 'g', ń: 'n', ó: 'o', ö: 'o', ú: 'u', ı: 'i', ş: 'sh', ç: 'ch', "'": '', 'ʼ': '' };
  return String(text || '').toLowerCase().replace(/[ǵğńóöúışç'ʼ]/g, (c) => map[c] ?? '')
    .replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 60);
}

/** deps: { app, t (admin texts), lang(), role(), money(n), title(i18n), icon(name), toast(msg, bad) }
 *  opts: { kinds: [...], titleKey: 'catalog' | 'masters' } */
export function createCatalog(deps, opts) {
  const KINDS = opts.kinds;
  const st = { kind: KINDS[0], rows: {}, q: '', editing: null };
  const c = () => CAT[deps.lang()];

  async function load(kind, force = false) {
    if (st.rows[kind] && !force) return;
    const r = await api.list(kind);
    // the 'all' chip is a categories row only for the site's order; it is not a category to edit or pick
    if (r.ok && r.data) st.rows[kind] = kind === 'categories' ? r.data.items.filter((x) => x.slug !== 'all') : r.data.items;
    else { st.rows[kind] = st.rows[kind] || []; deps.toast(deps.t().netError, true); }
  }

  async function render() {
    paint();
    const need = [st.kind];
    if (st.kind === 'products' || st.kind === 'categories') need.push('categories', 'products');
    if (st.kind === 'bundles') need.push('products');
    if (st.kind === 'services' || st.kind === 'works') need.push('masters');
    if (st.kind === 'works') need.push('categories');
    await Promise.all([...new Set(need)].map((k) => load(k)));
    paint();
  }

  /** A category without its own name shows the site's label for its slug (data/i18n.js: works.catFade, shop.catShampun). */
  function siteCatLabel(cat) {
    const lang = deps.lang();
    const key = `cat${cat.slug.charAt(0).toUpperCase()}${cat.slug.slice(1)}`;
    const group = cat.kind === 'work' ? 'works' : 'shop';
    return ((STRINGS[lang] || STRINGS.qq)[group] || {})[key] || '';
  }
  function rowName(kind, row) {
    if (kind === 'categories') return deps.title(row.name) || siteCatLabel(row) || row.slug;
    const v = row[NAME_KEY[kind]];
    return (typeof v === 'string' ? v : deps.title(v)) || row.slug || `#${row.id}`;
  }
  function masterName(id) {
    const ms = (st.rows.masters || []).find((x) => x.id === id);
    return ms ? ms.name : '';
  }
  const isMaster = () => deps.role() === 'master';
  function catName(id) {
    const cat = (st.rows.categories || []).find((x) => x.id === id);
    return cat ? deps.title(cat.name) || siteCatLabel(cat) || cat.slug : '';
  }

  function paint() {
    const x = c();
    const canAdd = !(isMaster() && st.kind === 'masters');
    const head = h('div', { class: 'head' }, h('h1', { class: 'title', text: deps.t()[opts.titleKey] }),
      canAdd ? h('button', { type: 'button', class: 'btn btn-ice add', onclick: () => openForm(null) }, '+ ', x.add) : null);
    const chips = h('div', { class: 'chips', role: 'group' }, KINDS.map((k) => h('button', {
      type: 'button', class: `chip${st.kind === k ? ' on' : ''}`, 'aria-pressed': String(st.kind === k),
      onclick: () => { st.kind = k; st.q = ''; render(); } }, x[k], st.rows[k] ? h('b', { text: String(st.rows[k].length) }) : null)));
    const parts = [head, chips];
    const rows = st.rows[st.kind];
    if (st.kind === 'products') {
      const input = h('input', { type: 'search', value: st.q, placeholder: x.find, 'aria-label': x.find });
      input.addEventListener('input', () => { st.q = input.value; paintList(); });
      parts.push(h('div', { class: 'search' }, deps.icon('search'), input));
    }
    const list = h('div', { class: 'cat-list' });
    parts.push(list);
    deps.app.replaceChildren(...parts);
    paintList();

    function paintList() {
      if (!rows) { list.replaceChildren(h('div', { class: 'skeleton' }), h('div', { class: 'skeleton' })); return; }
      const q = st.q.trim().toLowerCase();
      const shown = rows.filter((r) => !q || JSON.stringify(r[NAME_KEY[st.kind]] || '').toLowerCase().includes(q));
      if (!shown.length) { list.replaceChildren(h('p', { class: 'empty', text: x.empty })); return; }
      list.replaceChildren(...shown.map((r) => itemRow(r)));
    }
  }

  function itemRow(r) {
    const x = c();
    const tags = [];
    if (!r.active) tags.push(h('span', { class: 'badge st-cancelled', text: x.off }));
    if (r.sample) tags.push(h('span', { class: 'tag-sample', text: x.sample }));
    if (st.kind === 'products') {
      if (r.stockCount <= 0) tags.push(h('span', { class: 'badge st-new', text: x.out }));
      else if (r.stockCount <= LOW_STOCK) tags.push(h('span', { class: 'badge st-preparing', text: x.left.replace('{n}', r.stockCount) }));
    }
    let sub = '';
    let right = '';
    if (st.kind === 'products') { sub = catName(r.categoryId); right = deps.money(r.price); }
    if (st.kind === 'bundles') { sub = `${(r.items || []).length} × · −${r.discountPct}%`; right = deps.money(r.price); }
    if (st.kind === 'courses') { sub = r.lessonsCount ? `${r.lessonsCount} ✕` : ''; right = deps.money(r.price); }
    if (st.kind === 'categories') { sub = x.kinds[r.kind] || r.kind; }
    if (st.kind === 'masters') { sub = [deps.title(r.role), r.experienceYears ? `${r.experienceYears} ${x.years}` : ''].filter(Boolean).join(' · '); }
    if (st.kind === 'services') { sub = [masterName(r.masterId), r.minutes ? `${r.minutes} ${x.min}` : ''].filter(Boolean).join(' · '); right = deps.money(r.price); }
    if (st.kind === 'works') { sub = [masterName(r.masterId), catName(r.categoryId)].filter(Boolean).join(' · '); }
    if (st.kind === 'products') sub = [sub, `${x.stock}: ${r.stockCount}`].filter(Boolean).join(' · ');
    if (st.kind === 'courses') sub = r.lessonsCount ? `${x.f.lessonsCount}: ${r.lessonsCount}` : '';
    return h('div', { class: `row${r.active ? '' : ' st-cancelled'}` },
      h('button', { type: 'button', class: 'open', onclick: () => openForm(r) },
        h('span', { class: 'body' },
          h('span', { class: 'line' }, h('span', { class: 'who', text: rowName(st.kind, r) }), right ? h('span', { class: 'sum', text: right }) : null),
          h('span', { class: 'line' }, h('span', { class: 'item', text: sub }), h('span', { class: 'tags' }, tags)))));
  }

  /* ---------- the edit sheet ---------- */
  function closeForm() {
    document.querySelector('.sheet-bg')?.remove();
    document.body.classList.remove('locked');
    st.editing = null;
  }

  function openForm(row) {
    closeForm();
    const kind = st.kind;
    const x = c();
    const isOwner = deps.role() === 'owner';
    const creating = !row;
    const value = creating ? { active: true, discountPct: 0, stockCount: 0, items: [] } : structuredClone(row);
    if (creating && (kind === 'services' || kind === 'works') && (st.rows.masters || []).length === 1) value.masterId = st.rows.masters[0].id;
    st.editing = { kind, row };
    const errs = {};
    const fieldEls = [];

    function wrap(key, label, control, hint) {
      const err = h('span', { class: 'f-err', hidden: true });
      errs[key] = err;
      return h('label', { class: 'field' }, h('span', { class: 'f-label', text: label }), control, hint || null, err);
    }
    function i18nField(key, long, required) {
      const cur = value[key] || {};
      const mk = (lang) => {
        const el = h(long ? 'textarea' : 'input', { rows: long ? '3' : null, 'aria-label': `${x.f[key]} (${lang})` });
        el.value = cur[lang] || '';
        el.addEventListener('input', () => {
          value[key] = { ...(value[key] || {}), [lang]: el.value };
          if (creating && key === NAME_KEY[kind] && lang === 'qq' && !slugTouched && slugEl) { slugEl.value = slugify(el.value); value.slug = slugEl.value; }
        });
        return h('span', { class: 'lang-row' }, h('span', { class: 'lang-tag', text: lang }), el);
      };
      const more = h('details', { class: 'more-langs' }, h('summary', { text: x.otherLangs }), OTHER.map(mk));
      if (OTHER.some((l) => cur[l])) more.open = true;
      return wrap(key, `${x.f[key]}${required ? ' *' : ''}`, h('span', { class: 'i18n' }, mk('qq'), mk('uz'), more));
    }
    let slugEl = null;
    let slugTouched = false;

    for (const [key, type, required, who] of SPEC[kind]) {
      if (who === 'owner' && !isOwner) continue;
      if (who === 'staff' && isMaster()) continue;
      if ((type === 'slug' || type === 'kind') && !creating) continue;
      const label = `${x.f[key]}${required ? ' *' : ''}`;
      if (type === 'i18n' || type === 'long') { fieldEls.push(i18nField(key, type === 'long', required)); continue; }
      if (type === 'bool') {
        const box = h('input', { type: 'checkbox' });
        box.checked = Boolean(value[key]);
        box.addEventListener('change', () => { value[key] = box.checked; });
        const err = h('span', { class: 'f-err', hidden: true });
        errs[key] = err;
        fieldEls.push(h('label', { class: 'toggle' }, box, h('span', { text: x.f[key] }), err));
        continue;
      }
      if (type === 'category' || type === 'kind' || type === 'master') {
        const sel = h('select', {});
        sel.append(h('option', { value: '', text: x.choose }));
        const opts = type === 'kind' ? ['product', 'work'].map((k) => [k, x.kinds[k]])
          : type === 'master' ? (st.rows.masters || []).map((ms) => [String(ms.id), ms.name])
            : (st.rows.categories || []).filter((cat) => cat.kind === CAT_KIND[kind] && (cat.active || cat.id === value[key]))
              .map((cat) => [String(cat.id), deps.title(cat.name) || cat.slug]);
        for (const [v, text] of opts) sel.append(h('option', { value: v, text }));
        sel.value = value[key] == null ? '' : String(value[key]);
        sel.addEventListener('change', () => { value[key] = type === 'kind' ? sel.value : Number(sel.value) || null; });
        fieldEls.push(wrap(key, label, sel));
        continue;
      }
      if (type === 'items') { fieldEls.push(wrap(key, label, itemsEditor(value))); continue; }
      if (type === 'photo') {
        fieldEls.push(h('div', { class: 'field' }, h('span', { class: 'f-label', text: label }),
          photoField({ url: value[key], texts: x.photo, toast: deps.toast, onChange: (u) => { value[key] = u; } }),
          errs[key] = h('span', { class: 'f-err', hidden: true })));
        if (kind === 'products' && !creating) {
          fieldEls.push(h('div', { class: 'field' }, productMedia({ pid: row.id, texts: x.media, photoTexts: x.photo, toast: deps.toast, icon: deps.icon })));
        }
        continue;
      }
      const input = h('input', { inputmode: type === 'decimal' ? 'decimal' : type === 'text' || type === 'slug' ? null : 'numeric', autocomplete: 'off' });
      input.value = value[key] == null ? '' : String(value[key]);
      if (type === 'slug') { slugEl = input; input.addEventListener('input', () => { slugTouched = true; }); }
      input.addEventListener('input', () => {
        if (type === 'money' || type === 'int') input.value = input.value.replace(/\D/g, '');
        const raw = input.value.trim();
        value[key] = type === 'money' || type === 'int' ? (raw === '' ? null : Number(raw)) : raw;
      });
      const hint = type === 'money' ? h('span', { class: 'f-hint', text: deps.t().sum }) : null;
      fieldEls.push(wrap(key, label, input, hint));
    }
    if (kind === 'bundles' && !creating) {
      fieldEls.splice(2, 0, h('div', { class: 'block' }, h('div', { class: 'kv' }, h('span', { text: x.bundlePrice }),
        h('span', { text: row.originalPrice && row.originalPrice !== row.price ? `${deps.money(row.price)} (${deps.money(row.originalPrice)})` : deps.money(row.price) }))));
    }

    const saveBtn = h('button', { type: 'submit', class: 'btn btn-ice btn-full', text: x.save });
    const form = h('form', { class: 'cat-form', novalidate: true }, fieldEls, h('div', { class: 'actions' }, saveBtn,
      creating ? null : h('button', { type: 'button', class: row.active ? 'btn btn-danger btn-full' : 'btn btn-full',
        text: row.active ? x.disable : x.enable, onclick: () => toggleActive(kind, row) })));
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      for (const el of Object.values(errs)) el.hidden = true;
      saveBtn.disabled = true;
      const body = creating ? clean(value) : diff(row, value);
      if (!creating && !Object.keys(body).length) { closeForm(); return; }
      const r = creating ? await api.create(kind, body) : await api.patch(kind, row.id, { ...body, updatedAt: row.updatedAt });
      saveBtn.disabled = false;
      if (r.ok && r.data) { deps.toast(x.saved); upsert(kind, r.data); closeForm(); paint(); return; }
      if (r.status === 422 && r.data && r.data.fields) return showErrors(r.data.fields);
      if (r.status === 409 && r.data && r.data.error === 'slug_taken') return showErrors({ slug: 'slug_taken' });
      if (r.status === 409 && r.data && r.data.error === 'stale') {
        deps.toast(x.stale, true);
        await load(kind, true);
        const fresh = st.rows[kind].find((it) => it.id === row.id);
        if (fresh) openForm(fresh);
        return;
      }
      deps.toast(deps.t().netError, true);
    });
    function showErrors(fields) {
      let first = null;
      for (const [k, code] of Object.entries(fields)) {
        const el = errs[k];
        if (!el) { deps.toast(`${k}: ${x.err[code] || code}`, true); continue; }
        el.textContent = x.err[code] || code;
        el.hidden = false;
        first = first || el;
      }
      first?.closest('.field, .toggle')?.scrollIntoView({ block: 'center' });
    }

    const sheet = h('div', { class: 'sheet', role: 'dialog', 'aria-modal': 'true', 'aria-label': creating ? x.newTitle : rowName(kind, row) },
      h('div', { class: 'grab' }),
      h('div', { class: 'sheet-head' }, h('strong', { class: 'sheet-title', text: creating ? `${x.newTitle}: ${x[kind]}` : rowName(kind, row) }),
        h('button', { type: 'button', class: 'icon-btn', 'aria-label': deps.t().close, onclick: closeForm }, deps.icon('close'))),
      form);
    const bg = h('div', { class: 'sheet-bg', onclick: (e) => { if (e.target === bg) closeForm(); } }, sheet);
    document.body.append(bg);
    document.body.classList.add('locked');
  }

  function itemsEditor(value) {
    const x = c();
    const box = h('div', { class: 'items-ed' });
    const products = (st.rows.products || []).filter((p) => p.active);
    function paintItems() {
      const rows = (value.items || []).map((it, i) => {
        const p = (st.rows.products || []).find((pr) => pr.id === it.productId);
        const qty = h('input', { inputmode: 'numeric', value: String(it.qty), 'aria-label': 'qty', class: 'qty' });
        qty.addEventListener('input', () => { qty.value = qty.value.replace(/\D/g, '').slice(0, 2); value.items[i] = { ...it, qty: Number(qty.value) || 1 }; });
        return h('div', { class: 'item-row' }, h('span', { class: 'item', text: p ? deps.title(p.name) : `#${it.productId}` }), qty,
          h('button', { type: 'button', class: 'link', 'aria-label': x.remove, onclick: () => { value.items.splice(i, 1); paintItems(); } }, deps.icon('close')));
      });
      const sel = h('select', { 'aria-label': x.addItem });
      sel.append(h('option', { value: '', text: `+ ${x.addItem}` }));
      for (const p of products) if (!(value.items || []).some((it) => it.productId === p.id)) sel.append(h('option', { value: String(p.id), text: `${deps.title(p.name)} · ${deps.money(p.price)}` }));
      sel.addEventListener('change', () => { if (sel.value) { value.items = [...(value.items || []), { productId: Number(sel.value), qty: 1 }]; paintItems(); } });
      box.replaceChildren(...rows, (value.items || []).length < 10 ? sel : null, h('span', { class: 'f-hint', text: c().priceAfterSave }));
    }
    paintItems();
    return box;
  }

  function clean(value) {
    const out = {};
    for (const [key, type] of SPEC[st.editing.kind]) {
      const v = value[key];
      if (v === undefined || v === null || v === '') continue;
      if (type === 'i18n' || type === 'long') { if (Object.values(v).some((s) => String(s).trim())) out[key] = v; continue; }
      out[key] = v;
    }
    return out;
  }
  function diff(before, after) {
    const out = {};
    for (const [key, type] of SPEC[st.editing.kind]) {
      if (type === 'slug' || type === 'kind') continue;
      if (JSON.stringify(before[key] ?? null) !== JSON.stringify(after[key] ?? null)) out[key] = after[key] ?? null;
    }
    return out;
  }
  function upsert(kind, item) {
    const rows = st.rows[kind] || [];
    const i = rows.findIndex((r) => r.id === item.id);
    if (i >= 0) rows[i] = item; else rows.push(item);
    st.rows[kind] = rows;
  }
  async function toggleActive(kind, row) {
    const x = c();
    if (row.active && !window.confirm(x.disableAsk)) return;
    const r = row.active ? await api.off(kind, row.id) : await api.patch(kind, row.id, { active: true, updatedAt: row.updatedAt });
    if (r.ok && r.data) { upsert(kind, r.data); deps.toast(x.saved); closeForm(); paint(); return; }
    if (r.status === 409 && r.data && r.data.error === 'in_use') return deps.toast(x.inUse, true);
    if (r.status === 409) { deps.toast(x.stale, true); await load(kind, true); closeForm(); paint(); return; }
    deps.toast(deps.t().netError, true);
  }

  return { render, close: closeForm, isOpen: () => Boolean(st.editing) };
}
