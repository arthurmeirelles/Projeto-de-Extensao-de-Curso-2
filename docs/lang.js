// ---------------------------------------------
// Language switcher (shared across all pages)
//
// Relies on cookies.js (getCookie/setCookie) being loaded first.
// The current locale is read from <html lang="..."> rather than
// re-detected here, since the page has already been served under
// the correct /en/ or /pt-BR/ route by the time this runs.
// ---------------------------------------------
const LANG_COOKIE_NAME = "hr_lang";

document.addEventListener("DOMContentLoaded", () => {
  const currentLocale = document.documentElement.lang || "en";
  const options = document.querySelectorAll("[data-lang-option]");

  options.forEach((btn) => {
    const optionLocale = btn.getAttribute("data-lang-option");

    if (optionLocale === currentLocale) {
      btn.classList.add("active");
      btn.setAttribute("aria-current", "true");
    }

    btn.addEventListener("click", () => {
      if (optionLocale === currentLocale) return;

      // A manual choice always wins over Accept-Language / navigator.languages
      // detection from now on.
      setCookie(LANG_COOKIE_NAME, optionLocale, 365);

      // Swap the locale segment of the current path, keeping the same page.
      // "/en/employees.html" -> "/pt-BR/employees.html"
      const page = window.location.pathname.split("/").pop() || "index.html";
      window.location.href = `../${optionLocale}/${page}`;
    });
  });
});
