// The front door's page script, loaded in the head: the day and night printing (shared with the course books,
// which keep the reader's choice under the same name), and the page turn into and out of a book.
(function () {
  var root = document.documentElement;
  var KEY = "course-book-theme";
  var mem = null;  // the choice, kept here too, so the switch still works where storage is blocked
  function stored() { try { var v = localStorage.getItem(KEY); return v === null ? mem : v; } catch (e) { return mem; } }
  function store(v) { mem = v; try { if (v) localStorage.setItem(KEY, v); else localStorage.removeItem(KEY); } catch (e) {} }
  function apply(v) { if (v) root.setAttribute("data-theme", v); else root.removeAttribute("data-theme"); }
  // at load, only a stored choice is applied: a printing the host page already set stays
  if (stored()) apply(stored());

  // Turning the page. This page stands before every book (its leaf is -1): leaving it for a book records that,
  // so a book that turns by leaf (Deep Learning) turns forward; a book that turns by address turns or cuts by
  // its own rule. Arriving here from a page of a book on this site turns back; anything else cuts.
  var LEAF = "course-book-leaf";
  window.addEventListener("pageswap", function () {
    try { sessionStorage.setItem(LEAF, root.getAttribute("data-leaf")); } catch (e) {}
  });
  window.addEventListener("pagereveal", function (e) {
    if (!e.viewTransition) return;
    e.viewTransition.ready.catch(function () {});
    e.viewTransition.finished.catch(function () {});
    var from = null;
    try { from = navigation.activation.from.url; } catch (x) {}
    try { sessionStorage.removeItem(LEAF); } catch (x) {}
    // the books' addresses on this site, written by the build: <meta name="books" content="/a/ /b/">
    var meta = document.querySelector('meta[name="books"]');
    var bases = meta ? meta.content.split(" ") : [];
    var ok = false;
    try {
      var u = new URL(from, location.href);
      ok = u.origin === location.origin && bases.some(function (b) { return b && u.pathname.indexOf(b) === 0; });
    } catch (x) {}
    if (!ok || !e.viewTransition.types) { e.viewTransition.skipTransition(); return; }
    e.viewTransition.types.add("back");
  });

  // Each spine's title at the largest size that fits the spine (up to the face's --sp-max), whatever its length:
  // a later book's title fits without a change here.
  function fitSpines() {
    var boxes = document.querySelectorAll(".sp-title");
    for (var i = 0; i < boxes.length; i++) {
      var box = boxes[i], t = box.firstElementChild;
      if (!t) continue;
      var W = box.clientWidth, H = box.clientHeight, lo = 9;
      var hi = parseFloat(getComputedStyle(box).getPropertyValue("--sp-max")) || 26;
      var fits = function (px) { t.style.fontSize = px + "px"; var r = t.getBoundingClientRect(); return r.width <= W && r.height <= H; };
      if (fits(hi)) continue;
      for (var k = 0; k < 10; k++) { var mid = (lo + hi) / 2; if (fits(mid)) lo = mid; else hi = mid; }
      t.style.fontSize = lo + "px";
    }
  }
  var pending = 0;
  function refit() { cancelAnimationFrame(pending); pending = requestAnimationFrame(fitSpines); }

  document.addEventListener("DOMContentLoaded", function () {
    fitSpines();
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(refit);
    window.addEventListener("resize", refit);
    var mode = document.querySelector(".mode");
    if (!mode) return;
    var label = function () {
      var v = stored() || "auto";
      mode.textContent = v === "dark" ? "☾" : v === "light" ? "☀" : "◐";
      mode.setAttribute("aria-label", "Printing: " + (v === "auto" ? "follows the system" : v === "dark" ? "night" : "day") + ". Change it.");
    };
    label();
    mode.addEventListener("click", function () {
      var v = stored() || "auto";
      var next = v === "auto" ? "light" : v === "light" ? "dark" : null;
      store(next); apply(next); label();
    });
    // A page restored from the back-forward cache takes up a choice made in a book meanwhile.
    window.addEventListener("pageshow", function (e) { if (e.persisted) { apply(stored()); label(); } });
  });
})();
