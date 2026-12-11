// ---------------------------------------------
// Theme toggle (shared across all pages)
//
// The actual theme is set synchronously by an inline script in each
// page's <head> (before first paint, so there's no flash of the wrong
// theme). This file just keeps that choice in sync with the toggle
// button and saves it so it persists across page navigations.
//
// Relies on cookies.js (getCookie/setCookie) being loaded first.
// ---------------------------------------------
const root = document.documentElement;
const THEME_COOKIE_NAME = "hr_theme";

const TOGGLE_LABELS = {
  en: { toDark: "Switch to dark mode", toLight: "Switch to light mode" },
  "pt-BR": { toDark: "Mudar para modo escuro", toLight: "Mudar para modo claro" },
};

let currentTheme = root.getAttribute("data-theme") || "light";

function applyTheme(theme) {
  currentTheme = theme;
  root.setAttribute("data-theme", theme);
  setCookie(THEME_COOKIE_NAME, theme, 365);
  syncToggleState(theme);
}

function syncToggleState(theme) {
  const toggle = document.getElementById("themeToggle");
  if (!toggle) return;

  const locale = document.documentElement.lang || "en";
  const labels = TOGGLE_LABELS[locale] || TOGGLE_LABELS.en;

  toggle.setAttribute("aria-pressed", theme === "dark");
  toggle.setAttribute("aria-label", theme === "dark" ? labels.toLight : labels.toDark);
}

document.addEventListener("DOMContentLoaded", () => {
  // Reflect whatever theme is already active (set by the inline script)
  // onto the toggle button — don't re-decide the theme here.
  syncToggleState(currentTheme);

  const themeToggle = document.getElementById("themeToggle");
  if (themeToggle) {
    themeToggle.addEventListener("click", () => {
      applyTheme(currentTheme === "light" ? "dark" : "light");
    });
  }
});
