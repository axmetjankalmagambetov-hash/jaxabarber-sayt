// Renders oferta.html / maxfiylik.html from data/legal.js. Facts come from /api/site-config (settings.legal) and are
// written with textContent only; a missing fact stays a visible "[...]".
import { LANGS, HTML_LANG } from '../data/i18n.js';
import { LEGAL, LEGAL_UI } from '../data/legal.js';
import { getJson } from './checkout.js';

const doc = document.body.dataset.doc; // 'offer' | 'privacy'
const params = new URLSearchParams(window.location.search);
const lang = LANGS.includes(params.get('lang')) ? params.get('lang') : 'qq';
const text = LEGAL[doc][lang];
const ui = LEGAL_UI[lang];

function fill(el, template) {
  el.replaceChildren();
  template.split(/(\{[a-zA-Z]+\})/).forEach((part) => {
    const m = /^\{([a-zA-Z]+)\}$/.exec(part);
    if (!m) {
      el.append(part);
      return;
    }
    const slot = document.createElement('span');
    slot.className = 'legal-slot';
    slot.dataset.legal = m[1];
    slot.textContent = ui.missing;
    el.append(slot);
  });
}

function render() {
  document.documentElement.lang = HTML_LANG[lang] || lang;
  document.title = `${text.title} — Jaxa Barber`;
  document.getElementById('legal-title').textContent = text.title;
  document.getElementById('legal-updated').textContent = ui.updated;
  const back = document.getElementById('legal-back');
  back.textContent = ui.back;
  back.href = `./?lang=${lang}`;
  fill(document.getElementById('legal-intro'), text.intro);
  const body = document.getElementById('legal-body');
  body.replaceChildren();
  text.sections.forEach(([heading, paragraphs], i) => {
    const section = document.createElement('section');
    const h = document.createElement('h2');
    h.textContent = `${i + 1}. ${heading}`;
    section.append(h);
    paragraphs.forEach((p) => {
      const el = document.createElement('p');
      fill(el, p);
      section.append(el);
    });
    body.append(section);
  });
  document.querySelectorAll('[data-legal-lang]').forEach((a) => {
    const code = a.getAttribute('data-legal-lang');
    a.href = `?lang=${code}`;
    a.classList.toggle('is-active', code === lang);
    if (code === lang) a.setAttribute('aria-current', 'true');
  });
}

render();
getJson('/api/site-config').then((config) => {
  const facts = (config && config.legal) || {};
  document.querySelectorAll('.legal-slot').forEach((slot) => {
    const value = facts[slot.dataset.legal];
    if (typeof value === 'string' && value.trim()) {
      slot.textContent = value;
      slot.classList.add('is-filled');
    }
  });
});
