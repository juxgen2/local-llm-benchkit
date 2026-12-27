// Dark by default; a stored explicit choice wins.
(function () {
  const stored = localStorage.getItem("llm-benchkit-theme");
  if (stored === "light" || stored === "dark") {
    document.documentElement.dataset.theme = stored;
  }
  const toggle = document.querySelector("[data-theme-toggle]");
  if (!toggle) return;
  const syncLabel = () => {
    toggle.textContent =
      document.documentElement.dataset.theme === "light" ? "Dark mode" : "Light mode";
  };
  syncLabel();
  toggle.addEventListener("click", () => {
    const next =
      document.documentElement.dataset.theme === "light" ? "dark" : "light";
    document.documentElement.dataset.theme = next;
    localStorage.setItem("llm-benchkit-theme", next);
    syncLabel();
  });
})();