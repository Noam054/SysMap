// The side panel with the tabs.
// Wide screens: only the icons; it opens to the full panel while the mouse is on it (CSS only, see style.css).
// Narrow screens: hidden; the ☰ button slides it in, and choosing a tab (or tapping outside) closes it.
const body = document.body;
const sidebar = document.getElementById("sidebar");
const scrim = document.getElementById("scrim");
const openButton = document.getElementById("open-menu");

function setOpen(open) {
  body.classList.toggle("sidebar-open", open);
  scrim.hidden = !open;
  openButton.setAttribute("aria-expanded", String(open));
  if (open) sidebar.querySelector("nav a")?.focus();
}

openButton.addEventListener("click", () => setOpen(true));
scrim.addEventListener("click", () => setOpen(false));
sidebar.querySelectorAll("nav a").forEach((a) => a.addEventListener("click", () => { setOpen(false); a.blur(); }));
document.addEventListener("keydown", (e) => { if (e.key === "Escape" && body.classList.contains("sidebar-open")) setOpen(false); });
