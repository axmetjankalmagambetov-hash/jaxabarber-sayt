/* Marks today's row in the working hours on the visitor's device (Tashkent time). The page is a static file, so it
   cannot know the day when it was built. The word comes from <ul class="week" data-today="..."> (uz / qq / ru). */
(function () {
  "use strict";
  var list = document.querySelector(".week[data-today]");
  if (!list) { return; }
  var rows = list.querySelectorAll("li");
  if (rows.length !== 7) { return; }
  var now;
  try { now = new Date(new Date().toLocaleString("en-US", { timeZone: "Asia/Tashkent" })); } catch (e) { now = new Date(); }
  var row = rows[(now.getDay() + 6) % 7];  /* Monday = 0 */
  var em = document.createElement("em");
  em.textContent = list.getAttribute("data-today");
  row.classList.add("is-today");
  row.firstElementChild.appendChild(document.createTextNode(" "));
  row.firstElementChild.appendChild(em);
})();

/* The hidden editor's door (owner, 2026-11-13): 3 taps on the round logo within a second, or #tahrir in the address,
   open the editor's login. Visitors download nothing more: static/editor.js loads only then. The real protection is
   the password checked on the server. */
(function () {
  "use strict";
  var doc = document, logo = doc.querySelector(".mtop__me");
  if (!logo || doc.body.hasAttribute("data-editing")) { return; }
  var taps = [], loading = false;
  function open() {
    if (window.NavbatEditor) { window.NavbatEditor.login(); return; }
    if (loading) { return; }
    loading = true;
    var version = doc.body.getAttribute("data-v") ? "?v=" + doc.body.getAttribute("data-v") : "";
    var css = doc.createElement("link");
    css.rel = "stylesheet";
    css.href = "/static/editor.css" + version;
    doc.head.appendChild(css);
    var script = doc.createElement("script");
    script.src = "/static/editor.js" + version;
    script.onload = function () { loading = false; window.NavbatEditor.login(); };
    script.onerror = function () { loading = false; };
    doc.head.appendChild(script);
  }
  logo.addEventListener("click", function (event) {
    var now = Date.now();
    taps = taps.filter(function (t) { return now - t < 1000; });
    taps.push(now);
    if (taps.length > 1) { event.preventDefault(); }  /* taps 2-3 never scroll the page away */
    if (taps.length >= 3) { taps = []; open(); }
  });
  if (location.hash === "#tahrir") { open(); }
})();
