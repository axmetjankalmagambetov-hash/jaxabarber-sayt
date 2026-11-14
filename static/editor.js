/* The hidden editor (owner, 2026-11-13: "Jaxa changes his site himself, without code: 3 taps on the round logo ->
   login -> tap what to change -> a text editor for exactly that part").

   Loaded only after the 3 taps (static/site.js) or on the draft page (?tahrir=1, server side, with a session), so
   visitors never download it. The server (sayt_app.py) checks the session and every value; this file only builds
   the forms. All text goes into the DOM with textContent (never innerHTML). UI language: Uzbek. */
(function () {
  "use strict";
  var doc = document, body = doc.body;
  var LANGS = [["uz", "UZ"], ["qq", "QQ"], ["ru", "RU"]];
  var DAYS = ["Dushanba", "Seshanba", "Chorshanba", "Payshanba", "Juma", "Shanba", "Yakshanba"];
  var pageLang = (doc.documentElement.getAttribute("lang") || "uz") === "kaa" ? "qq" : doc.documentElement.getAttribute("lang");
  var state = null, sheet = null, shade = null, menu = null;

  /* ------------------------------------------------------------------ small helpers */
  function el(tag, attrs, children) {
    var node = doc.createElement(tag);
    Object.keys(attrs || {}).forEach(function (key) {
      if (key === "text") { node.textContent = attrs[key]; }
      else if (key === "on") { Object.keys(attrs.on).forEach(function (ev) { node.addEventListener(ev, attrs.on[ev]); }); }
      else if (attrs[key] !== null && attrs[key] !== undefined && attrs[key] !== false) { node.setAttribute(key, attrs[key]); }
    });
    (children || []).forEach(function (child) { if (child) { node.appendChild(child); } });
    return node;
  }

  function api(op, payload) {
    var options = { method: payload ? "POST" : "GET", credentials: "same-origin", headers: {} };
    if (payload) { options.headers["Content-Type"] = "application/json"; options.body = JSON.stringify(payload); }
    return fetch("/api/editor/" + op, options).then(function (response) {
      return response.json().catch(function () { return {}; }).then(function (data) {
        if (!response.ok) { var error = new Error(data.error || "Xatolik"); error.status = response.status; throw error; }
        return data;
      });
    });
  }

  function toast(text) {
    var note = el("div", { "class": "ed ed-toast", role: "status", text: text });
    body.appendChild(note);
    setTimeout(function () { note.remove(); }, 2600);
  }

  function editUrl(on) {
    var url = new URL(location.href);
    if (on) { url.searchParams.set("tahrir", "1"); } else { url.searchParams.delete("tahrir"); }
    url.hash = "";
    return url.pathname + url.search;
  }

  function reloadKeepingPlace() {
    try { sessionStorage.setItem("ed-scroll", String(window.pageYOffset)); } catch (e) { /* private mode */ }
    location.replace(editUrl(true));
  }

  function close() {
    if (sheet) { sheet.remove(); sheet = null; }
    if (shade) { shade.remove(); shade = null; }
    if (menu) { menu.remove(); menu = null; }
  }

  function openSheet(title, content, actions, extraClass) {
    close();
    shade = el("div", { "class": "ed-shade", on: { click: close } });
    var error = el("p", { "class": "ed-error", hidden: "" });
    sheet = el("section", { "class": "ed ed-sheet" + (extraClass ? " " + extraClass : ""), role: "dialog", "aria-modal": "true",
                            "aria-label": title }, [
      el("header", { "class": "ed-sheet__head" }, [
        el("h3", { text: title }),
        el("button", { "class": "ed-x", type: "button", "aria-label": "Yopish", text: "×", on: { click: close } })
      ]),
      el("div", { "class": "ed-sheet__body" }, [error, content]),
      actions ? el("footer", { "class": "ed-sheet__foot" }, actions) : null
    ]);
    sheet.showError = function (text) { error.textContent = text; error.hidden = !text; };
    body.appendChild(shade);
    body.appendChild(sheet);
    var first = sheet.querySelector("input, textarea");
    if (first && window.matchMedia("(pointer: fine)").matches) { first.focus(); }
    return sheet;
  }

  /* ------------------------------------------------------------------ login (3 taps on the logo) */
  function login() {
    var user = el("input", { "class": "ed-input", autocomplete: "username", autocapitalize: "none", spellcheck: "false" });
    var pass = el("input", { "class": "ed-input", type: "password", autocomplete: "current-password" });
    var go = el("button", { "class": "ed-btn", type: "submit", text: "Kirish" });
    var form = el("form", { on: { submit: function (event) {
      event.preventDefault();
      go.disabled = true;
      api("login", { login: user.value, password: pass.value }).then(function () {
        location.assign(editUrl(true));
      }).catch(function (error) {
        go.disabled = false;
        sheet.showError(error.message);
      });
    } } }, [
      el("p", { text: "Saytni tahrirlash uchun kiring." }),
      field("Login", user), field("Parol", pass), go
    ]);
    openSheet("Tahrirlash", form, null, "ed-login");
  }

  function field(label, input, counter) {
    return el("label", { "class": "ed-field" }, [el("span", { "class": "ed-label" }, [el("span", { text: label }), counter || null]),
                                                 input]);
  }

  /* ------------------------------------------------------------------ the editing page */
  function schemaOf(key) {
    for (var i = 0; i < state.schema.length; i++) { if (state.schema[i].key === key) { return state.schema[i]; } }
    return null;
  }

  function bar() {
    var count = el("span", { "class": "ed-bar__count" });
    var publish = el("button", { "class": "ed-btn ed-btn--light ed-btn--small", type: "button", text: "Chiqarish",
                                 on: { click: confirmPublish } });
    var node = el("div", { "class": "ed ed-bar", role: "toolbar", "aria-label": "Tahrirlash" }, [
      el("span", { "class": "ed-bar__title", text: "✎ Tahrirlash" }), count, el("span", { "class": "ed-bar__spacer" }),
      el("button", { "class": "ed-btn ed-btn--ghost ed-btn--small", type: "button", text: "Hammasi", on: { click: everything } }),
      publish,
      el("button", { "class": "ed-btn ed-btn--ghost ed-btn--small", type: "button", "aria-label": "Menyu", text: "⋯",
                     on: { click: more } })
    ]);
    node.refresh = function () {
      var n = state.changed.length;
      count.textContent = n ? n + " ta oʻzgarish" : "oʻzgarish yoʻq";
      publish.textContent = n ? "Chiqarish · " + n : "Chiqarish";
      publish.disabled = !n;
    };
    body.appendChild(node);
    return node;
  }

  function more() {
    if (menu) { close(); return; }
    close();
    function item(text, action) { return el("button", { type: "button", text: text, on: { click: function () { close(); action(); } } }); }
    menu = el("div", { "class": "ed ed-menu", role: "menu" }, [
      item("Versiyalar", versions),
      item("Parolni almashtirish", password),
      state.changed.length ? item("Oʻzgarishlarni bekor qilish", discard) : null,
      item("Saytni koʻrish", function () { location.assign(editUrl(false)); }),
      item("Chiqish", function () { api("logout", {}).then(function () { location.assign(editUrl(false)); }); })
    ]);
    shade = el("div", { "class": "ed-shade", style: "background:transparent", on: { click: close } });
    body.appendChild(shade);
    body.appendChild(menu);
  }

  function save(changes) {
    sheet && sheet.showError("");
    return api("draft", { rev: state.rev, changes: changes }).then(function () {
      toast("Saqlandi. Saytga chiqarish uchun «Chiqarish».");
      setTimeout(reloadKeepingPlace, 500);
    }).catch(function (error) {
      if (sheet) { sheet.showError(error.message); } else { toast(error.message); }
    });
  }

  function confirmPublish() {
    var labels = state.changed.map(function (key) { var f = schemaOf(key); return f ? f.label : key; });
    var list = el("ul", { "class": "ed-list" }, labels.map(function (label) { return el("li", { text: label }); }));
    openSheet("Saytga chiqarish", el("div", {}, [
      el("p", { "class": "ed-note", text: "Bu oʻzgarishlarni hamma koʻradi (1 daqiqa ichida):" }), list
    ]), [
      el("button", { "class": "ed-btn ed-btn--ghost", type: "button", text: "Hali emas", on: { click: close } }),
      el("button", { "class": "ed-btn", type: "button", text: "Chiqarish", on: { click: function () {
        api("publish", { rev: state.rev }).then(function () { toast("Saytga chiqdi ✓"); setTimeout(reloadKeepingPlace, 700); })
          .catch(function (error) { sheet.showError(error.message); });
      } } })
    ]);
  }

  function discard() {
    if (!window.confirm("Hali chiqarilmagan oʻzgarishlar oʻchiriladi. Davom etasizmi?")) { return; }
    api("discard", {}).then(reloadKeepingPlace).catch(function (error) { toast(error.message); });
  }

  function versions() {
    api("versions").then(function (data) {
      var items = data.versions.map(function (v) {
        var when = v.at ? new Date(v.at * 1000).toLocaleString("uz-UZ") : "";
        return el("li", {}, [
          el("span", {}, [el("span", { text: "Versiya " + v.rev }), el("small", { text: when + (v.by ? " · " + v.by : "") })]),
          el("button", { "class": "ed-btn ed-btn--ghost ed-btn--small", type: "button", text: "Qaytarish", on: { click: function () {
            api("restore", { rev: v.rev }).then(function () { toast("Qaytarildi. Endi «Chiqarish»."); setTimeout(reloadKeepingPlace, 600); })
              .catch(function (error) { sheet.showError(error.message); });
          } } })
        ]);
      });
      openSheet("Versiyalar", items.length ? el("ul", { "class": "ed-list" }, items)
        : el("p", { "class": "ed-note", text: "Hali eski versiya yoʻq." }));
    }).catch(function (error) { toast(error.message); });
  }

  function password() {
    var old = el("input", { "class": "ed-input", type: "password", autocomplete: "current-password" });
    var next = el("input", { "class": "ed-input", type: "password", autocomplete: "new-password" });
    var again = el("input", { "class": "ed-input", type: "password", autocomplete: "new-password" });
    var owner = state.role === "owner";
    openSheet(owner ? "Usta parolini tiklash" : "Parolni almashtirish", el("div", {}, [
      owner ? null : field("Eski parol", old), field("Yangi parol (kamida 10 belgi)", next), field("Yana bir marta", again)
    ]), [el("button", { "class": "ed-btn", type: "button", text: "Saqlash", on: { click: function () {
      if (next.value !== again.value) { sheet.showError("Yangi parollar mos emas"); return; }
      api("password", { old: old.value, "new": next.value }).then(function () { close(); toast("Parol almashtirildi ✓"); })
        .catch(function (error) { sheet.showError(error.message); });
    } } })]);
  }

  /* every field, grouped by section (also what is not visible on screen) */
  function everything() {
    var groups = {}, order = [];
    state.schema.forEach(function (f) {
      if (!groups[f.section_label]) { groups[f.section_label] = []; order.push(f.section_label); }
      groups[f.section_label].push(f);
    });
    var content = el("div", {});
    order.forEach(function (name) {
      content.appendChild(el("p", { "class": "ed-section", text: name.toUpperCase() }));
      content.appendChild(el("ul", { "class": "ed-list" }, groups[name].map(function (f) {
        return el("li", {}, [el("button", { "class": "ed-link", type: "button", on: { click: function () { edit([f.key]); } } }, [
          el("span", { text: f.label }), el("small", { text: (f.locked ? "Botda oʻzgartiriladi" : state.changed.indexOf(f.key) >= 0 ? "oʻzgargan" : f.hint || "") })
        ]), el("span", { text: "›" })]);
      })));
    });
    if (state.role === "owner") {
      var sample = el("input", { type: "checkbox" });
      sample.checked = state.sample;
      content.appendChild(el("p", { "class": "ed-section", text: "SAYT EGASI" }));
      content.appendChild(el("label", { "class": "ed-check" }, [sample, el("span", { text: "Namuna sahifa (Google koʻrmaydi, sharhlarda «namuna»)" })]));
      sample.addEventListener("change", function () { save({ sample: sample.checked }); });
    }
    openSheet("Barcha boʻlimlar", content);
  }

  /* ------------------------------------------------------------------ one sheet for the tapped part */
  function edit(keys) {
    var fields = keys.map(schemaOf).filter(Boolean);
    if (!fields.length) { return; }
    var readers = [], content = el("div", {});
    fields.forEach(function (f) {
      if (f.locked) {
        content.appendChild(el("p", { "class": "ed-note", text: f.label + ": usta botga ulangan, bu yerda emas, botda oʻzgartiring." }));
        return;
      }
      var built = builders[f.kind] ? builders[f.kind](f, state.values[f.key]) : null;
      if (built) { content.appendChild(built.node); readers.push([f.key, built.read]); }
    });
    var actions = readers.length ? [
      el("button", { "class": "ed-btn ed-btn--ghost", type: "button", text: "Bekor qilish", on: { click: close } }),
      el("button", { "class": "ed-btn", type: "button", text: "Saqlash", on: { click: function () {
        var changes = {};
        try { readers.forEach(function (pair) { changes[pair[0]] = pair[1](); }); }
        catch (error) { sheet.showError(error.message); return; }
        save(changes);
      } } })
    ] : null;
    openSheet(fields.length === 1 ? fields[0].label : fields.map(function (f) { return f.label; }).join(" · "), content, actions);
  }

  /* text in one or three languages; the page's own language first, with a live preview on the page */
  function textBuilder(f, value) {
    var multi = f.kind === "multiline", values = {}, inputs = {};
    if (typeof value === "string") { values.uz = value; } else if (value) { values = value; }
    var target = doc.querySelector('[data-edit~="' + f.key + '"]');
    var preview = target && target.getAttribute("data-edit") === f.key ? target.querySelector("[data-edit-text]") || target : null;
    var original = preview ? preview.textContent : "";
    var counter = el("span", {});
    var holder = el("div", {});
    function input(lang) {
      var node = el(multi ? "textarea" : "input", { "class": multi ? "ed-area" : "ed-input", maxlength: f.max || null,
                                                    lang: lang === "qq" ? "kaa" : lang, placeholder: lang === pageLang && original ? original : "" });
      node.value = values[lang] || "";
      node.addEventListener("input", function () {
        counter.textContent = node.value.length + (f.max ? " / " + f.max : "");
        if (preview && lang === pageLang) { preview.textContent = node.value || original; }
      });
      return node;
    }
    if (!f.per_lang) {
      inputs.uz = input("uz");
      holder.appendChild(inputs.uz);
    } else {
      var tabs = el("div", { "class": "ed-tabs", role: "tablist" });
      LANGS.forEach(function (pair) {
        inputs[pair[0]] = input(pair[0]);
        inputs[pair[0]].hidden = pair[0] !== pageLang;
        holder.appendChild(inputs[pair[0]]);
        var tab = el("button", { "class": "ed-tab" + (pair[0] === pageLang ? " is-on" : "") + (values.uz && !values[pair[0]] ? " is-stale" : ""),
                                 type: "button", role: "tab", text: pair[1], on: { click: function () {
          [].forEach.call(tabs.children, function (t) { t.classList.remove("is-on"); });
          tab.classList.add("is-on");
          LANGS.forEach(function (p) { inputs[p[0]].hidden = p[0] !== pair[0]; });
          counter.textContent = inputs[pair[0]].value.length + (f.max ? " / " + f.max : "");
        } } });
        tabs.appendChild(tab);
      });
      holder.insertBefore(tabs, holder.firstChild);
    }
    var current = inputs[f.per_lang ? pageLang : "uz"];
    counter.textContent = current.value.length + (f.max ? " / " + f.max : "");
    var note = f.per_lang ? el("p", { "class": "ed-note", text: "Har bir tilga alohida yozing. Boʻsh qolgan til oʻzbekchasini yoki saytning oʻz matnini koʻrsatadi. Oʻzbekcha matn saytda yangi alifboda chiqadi." }) : null;
    return {
      node: el("div", { "class": "ed-field" }, [el("span", { "class": "ed-label" }, [el("span", { text: f.hint || "" }), counter]), holder, note]),
      read: function () {
        if (!f.per_lang) { return inputs.uz.value; }
        var out = {};
        LANGS.forEach(function (p) { out[p[0]] = inputs[p[0]].value; });
        return out;
      }
    };
  }

  function lineInput(f, value, type) {
    var input = el("input", { "class": "ed-input", type: type || "text", inputmode: type === "number" ? "numeric" : null,
                              autocapitalize: "none" });
    input.value = value === null || value === undefined ? "" : value;
    return { node: field(f.hint || f.label, input), read: function () { return type === "number" ? Number(input.value) : input.value; } };
  }

  function loc(value) { return typeof value === "string" ? { uz: value } : value || {}; }

  var builders = {
    text: textBuilder,
    multiline: textBuilder,
    int: function (f, value) { return lineInput(f, value, "number"); },
    instagram: function (f, value) { return lineInput(f, value); },
    telegram: function (f, value) { return lineInput(f, value); },
    youtube: function (f, value) { return lineInput(f, value, "url"); },
    /* the master's photo: picked on the phone, cut to a centred square, shrunk to 800 px and re-encoded in the
       browser (WebP, JPEG where WebP cannot be written; a re-encode also drops EXIF / GPS), then uploaded */
    photo: function (f, value) {
      var current = value || null;
      var circle = el("div", { style: "width:140px;height:140px;margin:0 auto 14px;border-radius:50%;overflow:hidden;"
        + "background:#e5243b;display:grid;place-items:center;font:800 56px/1 Unbounded,system-ui;color:#fff;"
        + "box-shadow:0 0 0 4px #0a0a0b,0 0 0 7px #e5243b" });
      function show() {
        circle.textContent = "";
        if (current) {
          circle.appendChild(el("img", { src: "/" + current, alt: "", style: "width:100%;height:100%;object-fit:cover" }));
        } else { circle.textContent = "?"; }
      }
      show();
      var status = el("p", { "class": "ed-note", text: f.hint });
      var file = el("input", { type: "file", accept: "image/*", style: "display:none" });
      var pick = el("button", { "class": "ed-btn", type: "button", text: "📷 Rasm tanlash", on: { click: function () { file.click(); } } });
      var remove = el("button", { "class": "ed-btn ed-btn--ghost", type: "button", text: "Olib tashlash", on: { click: function () {
        current = null; show(); status.textContent = "Rasm olib tashlanadi (Saqlash bosilgandan keyin).";
      } } });
      file.addEventListener("change", function () {
        var chosen = file.files && file.files[0];
        if (!chosen) { return; }
        status.textContent = "Tayyorlanmoqda…";
        var url = URL.createObjectURL(chosen), img = new Image();
        img.onload = function () {
          var side = Math.min(img.naturalWidth, img.naturalHeight), out = Math.min(800, side);
          var canvas = doc.createElement("canvas");
          canvas.width = canvas.height = out;
          canvas.getContext("2d").drawImage(img, (img.naturalWidth - side) / 2, (img.naturalHeight - side) / 2, side, side, 0, 0, out, out);
          URL.revokeObjectURL(url);
          canvas.toBlob(function (blob) {
            function send(b) {
              status.textContent = "Yuklanmoqda…";
              fetch("/api/editor/upload", { method: "POST", credentials: "same-origin", headers: { "Content-Type": b.type }, body: b })
                .then(function (r) { return r.json().then(function (d) { if (!r.ok) { throw new Error(d.error || "Xatolik"); } return d; }); })
                .then(function (d) { current = d.path; show(); status.textContent = "Tayyor. Endi «Saqlash»."; })
                .catch(function (error) { status.textContent = ""; sheet.showError(error.message); });
            }
            if (blob && blob.type === "image/webp") { send(blob); return; }
            canvas.toBlob(function (jpeg) { send(jpeg); }, "image/jpeg", 0.86);  /* Safari before WebP encoding */
          }, "image/webp", 0.85);
        };
        img.onerror = function () { URL.revokeObjectURL(url); sheet.showError("Bu faylni ochib boʻlmadi"); };
        img.src = url;
      });
      return { node: el("div", { "class": "ed-field" }, [circle, el("div", { "class": "ed-row" }, [pick, remove]), status, file]),
               read: function () { return current; } };
    },
    phone: function (f, value) { return lineInput(f, value, "tel"); },
    coords: function (f, value) {
      var shown = el("p", { "class": "ed-note", text: value ? value.lat + ", " + value.lon : "Joy belgilanmagan" });
      var link = el("input", { "class": "ed-input", placeholder: "Yandex xarita havolasini shu yerga qoʻying" });
      var picked = value;
      var me = el("button", { "class": "ed-btn ed-btn--ghost", type: "button", text: "📍 Mening joylashuvim", on: { click: function () {
        if (!navigator.geolocation) { sheet.showError("Telefon joylashuvni bermadi"); return; }
        navigator.geolocation.getCurrentPosition(function (pos) {
          picked = { lat: pos.coords.latitude, lon: pos.coords.longitude };
          shown.textContent = picked.lat.toFixed(6) + ", " + picked.lon.toFixed(6) + " (salonda turib bosing)";
        }, function () { sheet.showError("Joylashuvga ruxsat berilmadi"); }, { enableHighAccuracy: true, timeout: 15000 });
      } } });
      return { node: el("div", { "class": "ed-field" }, [shown, me, el("div", { style: "height:12px" }), link]),
               read: function () { return link.value.trim() ? link.value.trim() : picked; } };
    },
    services: function (f, value) {
      var list = el("div", {}), rows = [];
      function addRow(s) {
        s = s || { name: {}, minutes: 30, price: 0 };
        var names = loc(s.name), inputs = {};
        LANGS.forEach(function (p) {
          inputs[p[0]] = el("input", { "class": "ed-input", placeholder: "Nomi (" + p[1] + ")", lang: p[0] === "qq" ? "kaa" : p[0] });
          inputs[p[0]].value = names[p[0]] || "";
        });
        var minutes = el("input", { "class": "ed-input", type: "number", inputmode: "numeric" });
        var price = el("input", { "class": "ed-input", type: "number", inputmode: "numeric" });
        var varies = el("input", { type: "checkbox" });
        minutes.value = s.minutes; price.value = s.price; varies.checked = !!s.varies;
        var row = { id: s.id, description: s.description, category: s.category, inputs: inputs, minutes: minutes, price: price, varies: varies };
        var card = el("div", { "class": "ed-card" }, [
          field("Nomi · UZ", inputs.uz), field("Nomi · QQ", inputs.qq), field("Nomi · RU", inputs.ru),
          el("div", { "class": "ed-row", style: "margin-top:10px" }, [field("Daqiqa", minutes), field("Narx (soʻm)", price)]),
          el("label", { "class": "ed-check" }, [varies, el("span", { text: "Narx «…dan» (oʻzgaruvchan)" })]),
          el("div", { "class": "ed-card__tools" }, [
            el("button", { "class": "ed-btn ed-btn--ghost ed-btn--small", type: "button", text: "↑", "aria-label": "Yuqoriga", on: { click: function () { move(row, -1); } } }),
            el("button", { "class": "ed-btn ed-btn--ghost ed-btn--small", type: "button", text: "↓", "aria-label": "Pastga", on: { click: function () { move(row, 1); } } }),
            el("button", { "class": "ed-btn ed-btn--ghost ed-btn--small", type: "button", text: "Oʻchirish", on: { click: function () {
              if (window.confirm("Bu xizmat oʻchirilsinmi?")) { rows.splice(rows.indexOf(row), 1); card.remove(); }
            } } })
          ])
        ]);
        row.card = card;
        rows.push(row);
        list.appendChild(card);
      }
      function move(row, step) {
        var at = rows.indexOf(row), to = at + step;
        if (to < 0 || to >= rows.length) { return; }
        rows.splice(at, 1); rows.splice(to, 0, row);
        rows.forEach(function (r) { list.appendChild(r.card); });
      }
      (value || []).forEach(addRow);
      var add = el("button", { "class": "ed-btn ed-btn--ghost", type: "button", text: "+ Xizmat qoʻshish", on: { click: function () { addRow(); } } });
      return { node: el("div", {}, [list, add]), read: function () {
        return rows.map(function (r) {
          var item = { name: {}, minutes: Number(r.minutes.value), price: Number(r.price.value), varies: r.varies.checked };
          LANGS.forEach(function (p) { item.name[p[0]] = r.inputs[p[0]].value; });
          if (r.id) { item.id = r.id; }
          if (r.description) { item.description = r.description; }
          if (r.category) { item.category = r.category; }
          return item;
        });
      } };
    },
    hours: function (f, value) {
      var byDay = {}, rows = [];
      (value || []).forEach(function (h) { byDay[h.day] = h; });
      var node = el("div", {});
      DAYS.forEach(function (name, day) {
        var h = byDay[day] || {}, off = el("input", { type: "checkbox" });
        var opens = el("input", { "class": "ed-input", type: "time", value: h.open || "09:00" });
        var closes = el("input", { "class": "ed-input", type: "time", value: h.close || "21:00" });
        off.checked = !h.open && !!value;
        var row = el("div", { "class": "ed-day" + (off.checked ? " is-off" : "") }, [
          el("label", { "class": "ed-check" }, [el("span", { text: name.slice(0, 3) }), off]), opens, closes]);
        off.addEventListener("change", function () { row.classList.toggle("is-off", off.checked); });
        rows.push({ off: off, opens: opens, closes: closes });
        node.appendChild(row);
      });
      node.insertBefore(el("p", { "class": "ed-note", text: "Belgi qoʻyilgan kun — dam olish." }), node.firstChild);
      return { node: node, read: function () {
        return rows.map(function (r) { return r.off.checked ? { open: null, close: null } : { open: r.opens.value, close: r.closes.value }; });
      } };
    },
    rules: function (f, value) {
      value = value || {};
      var cancel = el("input", { "class": "ed-input", type: "number", inputmode: "numeric", value: value.cancel_before_hours || 0 });
      var moves = el("input", { "class": "ed-input", type: "number", inputmode: "numeric", value: value.max_reschedules || 0 });
      var deposit = el("input", { type: "checkbox" });
      deposit.checked = !!value.deposit;
      return { node: el("div", {}, [
        field("Necha soat oldin bepul bekor qilish mumkin", cancel), field("Vaqtni necha marta koʻchirish mumkin", moves),
        el("label", { "class": "ed-check" }, [deposit, el("span", { text: "Baʼzi yozuvlar uchun oldindan toʻlov" })]),
        el("p", { "class": "ed-note", text: "Savol-javob matni shu raqamlardan oʻzi yoziladi." })
      ]), read: function () {
        return { cancel_before_hours: Number(cancel.value), max_reschedules: Number(moves.value), deposit: deposit.checked };
      } };
    },
    reviews: function (f, value) {
      var hidden = value || [], boxes = [];
      var items = (state.reviews || []).map(function (r, i) {
        if (!r.sample) { return null; }
        var box = el("input", { type: "checkbox" });
        box.checked = hidden.indexOf(i) >= 0;
        boxes.push([i, box]);
        return el("label", { "class": "ed-check" }, [box, el("span", { text: r.name + ": " + (r.text || "").slice(0, 60) })]);
      }).filter(Boolean);
      return { node: el("div", {}, [el("p", { "class": "ed-note", text: "Faqat «namuna» sharhlarni yashirish mumkin. Mijozlarning haqiqiy sharhlari botdan keladi." })].concat(items)),
               read: function () { return boxes.filter(function (b) { return b[1].checked; }).map(function (b) { return b[0]; }); } };
    }
  };

  /* ------------------------------------------------------------------ start */
  function startEditing() {
    api("state").then(function (data) {
      state = data;
      var top = bar();
      top.refresh();
      [].forEach.call(doc.querySelectorAll("[data-edit]"), function (node) { node.setAttribute("tabindex", "0"); });
      /* in edit mode a tap edits instead of following links (the language switch keeps edit mode) */
      doc.addEventListener("click", function (event) {
        if (event.target.closest(".ed")) { return; }
        var lang = event.target.closest(".langs__item");
        if (lang) { event.preventDefault(); location.assign(lang.getAttribute("href") + "?tahrir=1"); return; }
        var part = event.target.closest("[data-edit]");
        if (part || event.target.closest("a, button, summary")) { event.preventDefault(); event.stopPropagation(); }
        if (part) { edit(part.getAttribute("data-edit").split(/\s+/)); }
      }, true);
      doc.addEventListener("keydown", function (event) {
        if (event.key === "Escape") { close(); }
        if (event.key === "Enter" && event.target.getAttribute && event.target.getAttribute("data-edit")) {
          edit(event.target.getAttribute("data-edit").split(/\s+/));
        }
      });
      try {
        var y = sessionStorage.getItem("ed-scroll");
        if (y) { sessionStorage.removeItem("ed-scroll"); window.scrollTo({ top: parseFloat(y), behavior: "instant" }); }
      } catch (e) { /* private mode */ }
    }).catch(function (error) {
      if (error.status === 401) { location.replace(editUrl(false)); return; }
      toast(error.message);
    });
  }

  window.NavbatEditor = { login: login };
  if (body.hasAttribute("data-editing")) { startEditing(); }
})();
