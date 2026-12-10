// ---------------------------------------------
// Home page greeting (only used on index.html)
// Locale-aware: reads <html lang="..."> to pick wording and date format.
// ---------------------------------------------
const GREETINGS = {
  en: { morning: "Good morning", afternoon: "Good afternoon", evening: "Good evening" },
  "pt-BR": { morning: "Bom dia", afternoon: "Boa tarde", evening: "Boa noite" },
};

function timeOfDayGreeting(locale) {
  const hour = new Date().getHours();
  const words = GREETINGS[locale] || GREETINGS.en;
  if (hour < 12) return words.morning;
  if (hour < 18) return words.afternoon;
  return words.evening;
}

function formattedToday(locale) {
  const dateLocale = locale === "pt-BR" ? "pt-BR" : "en-US";
  return new Date().toLocaleDateString(dateLocale, {
    weekday: "long",
    month: "long",
    day: "numeric",
  });
}

// ---------------------------------------------
// Live stats (employees and departments).
// API_BASE_URL comes from common.js. The two requests are independent,
// so one failing leaves just its own "—" placeholder in place.
// ---------------------------------------------
function fetchJson(path) {
  return fetch(`${API_BASE_URL}${path}`).then((res) => {
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return res.json();
  });
}

function setStat(elementId, value, locale) {
  const el = document.getElementById(elementId);
  if (!el || !Number.isFinite(value)) return;
  el.textContent = value.toLocaleString(locale === "pt-BR" ? "pt-BR" : "en-US");
}

function loadStats(locale) {
  // GET /employees -> { active_employees: number }
  fetchJson("/employees")
    .then((data) => setStat("statEmployees", data.active_employees, locale))
    .catch((err) => console.warn("Couldn't load employee count:", err));

  // GET /departments -> [{ id, dept_name }, ...]
  fetchJson("/departments")
    .then((list) => setStat("statDepartments", list.length, locale))
    .catch((err) => console.warn("Couldn't load departments:", err));
}

document.addEventListener("DOMContentLoaded", () => {
  const locale = document.documentElement.lang || "en";
  const user = getCurrentUser(); // from auth.js

  document.getElementById("greetingWord").textContent = timeOfDayGreeting(locale);
  document.getElementById("greetingName").textContent = user.firstName;
  document.getElementById("todayDate").textContent = formattedToday(locale);

  loadStats(locale);
});