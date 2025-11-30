function showLoading(msg) {
const el = document.getElementById("loading-overlay");
if (!el) return;

if (msg) {
    const t = el.querySelector(".loading-text");
    if (t) t.textContent = msg;
}

  // remove any inline styles from previous calls
  // then show with class for CSS transition
el.classList.add("show");
}

function hideLoading() {
const el = document.getElementById("loading-overlay");
if (!el) return;

  // fade out: remove the "show" class (CSS handles the 0.3s transition)
el.classList.remove("show");
}

// Keep this auto-hook so uploads show the overlay
window.addEventListener("DOMContentLoaded", () => {
document.querySelectorAll("form").forEach(f => {
    f.addEventListener("submit", () => showLoading("Uploading…"));
});
});
