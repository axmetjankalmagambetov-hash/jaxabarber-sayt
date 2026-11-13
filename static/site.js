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
