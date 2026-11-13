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

/* Sections on phones (owner, 2026-11-14 picked the chip strip under the header): the chip of the section on screen is
   marked and scrolled into view (scroll-spy). On laptops the same links are the pill nav in the header. */
(function () {
  "use strict";
  var doc = document, nav = doc.getElementById("secnav");
  if (!nav || !("IntersectionObserver" in window)) { return; }
  var links = [].slice.call(nav.querySelectorAll("a"));
  var sections = links.map(function (a) { return doc.querySelector(a.getAttribute("href")); });
  function mark(index) {
    links.forEach(function (a, i) { a.classList.toggle("is-active", i === index); });
    var chip = links[index];
    if (chip && nav.scrollWidth > nav.clientWidth) {
      nav.scrollTo({ left: Math.max(0, chip.offsetLeft - 16), behavior: "smooth" });
    }
  }
  var visible = [];
  var spy = new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      var i = sections.indexOf(entry.target), at = visible.indexOf(i);
      if (entry.isIntersecting && at < 0) { visible.push(i); }
      if (!entry.isIntersecting && at >= 0) { visible.splice(at, 1); }
    });
    mark(visible.length ? Math.min.apply(null, visible) : -1);
  }, { rootMargin: "-35% 0px -55% 0px" });
  sections.forEach(function (s) { if (s) { spy.observe(s); } });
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
