// Runs before first paint (external file: the nginx CSP forbids inline scripts) so there is no light/dark flash.
(function () {
  try {
    var saved = localStorage.getItem("dalil-theme");
    var dark = saved ? saved === "dark" : window.matchMedia("(prefers-color-scheme: dark)").matches;
    document.documentElement.classList.toggle("dark", dark);
  } catch (e) { /* storage blocked: fall back to light */ }
})();
