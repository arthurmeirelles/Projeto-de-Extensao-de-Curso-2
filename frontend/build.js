#!/usr/bin/env node
/**
 * Static site generator for the Personnel mock HR app.
 *
 * Renders every template in templates/*.html once per locale defined
 * in locales/*.json, writing the result to <localeCode>/<templateName>.
 * e.g. templates/employees.html + locales/pt-BR.json -> pt-BR/employees.html
 *
 * Supports two placeholder types:
 *   {{ some.nested.key }}  -> looked up in the locale's JSON by dot path
 *   {{> partialName }}     -> inlines templates/partials/partialName.html
 *                             (its own {{ }} placeholders are resolved
 *                             against the same locale data afterward)
 *
 * Usage:
 *   node build.js
 *
 * IMPORTANT: the /en and /pt-BR folders are GENERATED OUTPUT.
 * Never hand-edit files inside them — edit the matching file in
 * templates/ and/or the strings in locales/*.json, then re-run this
 * script. Anything changed directly inside /en or /pt-BR will be
 * silently overwritten next time this runs.
 */

const fs = require("fs");
const path = require("path");

const ROOT = __dirname;
const PUBLIC = path.join(ROOT, "public")
const TEMPLATES_DIR = path.join(ROOT, "templates");
const PARTIALS_DIR = path.join(TEMPLATES_DIR, "partials");
const LOCALES_DIR = path.join(ROOT, "locales");

// ---------------------------------------------
// Load partials: templates/partials/header.html -> partials.header
// ---------------------------------------------
function loadPartials() {
  const partials = {};
  for (const file of fs.readdirSync(PARTIALS_DIR)) {
    if (!file.endsWith(".html")) continue;
    const name = path.basename(file, ".html");
    partials[name] = fs.readFileSync(path.join(PARTIALS_DIR, file), "utf8");
  }
  return partials;
}

// ---------------------------------------------
// Load locales: locales/pt-BR.json -> locales["pt-BR"]
// ---------------------------------------------
function loadLocales() {
  const locales = {};
  for (const file of fs.readdirSync(LOCALES_DIR)) {
    if (!file.endsWith(".json")) continue;
    const code = path.basename(file, ".json");
    locales[code] = JSON.parse(fs.readFileSync(path.join(LOCALES_DIR, file), "utf8"));
  }
  return locales;
}

// ---------------------------------------------
// Resolve a dot path like "pages.home.title" against a nested object
// ---------------------------------------------
function getPath(data, keyPath) {
  return keyPath.split(".").reduce((value, key) => {
    return value && typeof value === "object" ? value[key] : undefined;
  }, data);
}

// ---------------------------------------------
// {{> partialName}} -> that partial's raw HTML
// ---------------------------------------------
function resolvePartials(html, partials, context) {
  return html.replace(/\{\{>\s*([\w.-]+)\s*\}\}/g, (match, name) => {
    if (!(name in partials)) {
      throw new Error(`Unknown partial "${name}" referenced in ${context}`);
    }
    return partials[name];
  });
}

// ---------------------------------------------
// {{ some.key }} -> value from the locale's JSON, by dot path.
// Throws on a missing key instead of silently leaving "{{ }}" in the
// output — a typo'd key is much easier to fix at build time than to
// notice later on a live page.
// ---------------------------------------------
function resolveVars(html, data, context) {
  return html.replace(/\{\{\s*([\w.]+)\s*\}\}/g, (match, keyPath) => {
    const value = getPath(data, keyPath);
    if (value === undefined) {
      throw new Error(`Missing translation key "${keyPath}" in ${context}`);
    }
    return value;
  });
}

function render(templateHtml, data, partials, context) {
  const withPartials = resolvePartials(templateHtml, partials, context);
  return resolveVars(withPartials, data, context);
}

// ---------------------------------------------
// Build
// ---------------------------------------------
function build() {
  const partials = loadPartials();
  const locales = loadLocales();
  const templateFiles = fs.readdirSync(TEMPLATES_DIR).filter((f) => f.endsWith(".html"));

  let count = 0;

  for (const [localeCode, data] of Object.entries(locales)) {
    const outDir = path.join(PUBLIC, localeCode);
    fs.mkdirSync(outDir, { recursive: true });

    for (const templateFile of templateFiles) {
      const templatePath = path.join(TEMPLATES_DIR, templateFile);
      const templateHtml = fs.readFileSync(templatePath, "utf8");
      const context = `${templateFile} (${localeCode})`;

      const rendered = render(templateHtml, data, partials, context);

      fs.writeFileSync(path.join(outDir, templateFile), rendered, "utf8");
      count++;
      console.log(`  ${localeCode}/${templateFile}`);
    }
  }

  console.log(`\nBuilt ${count} page(s) across ${Object.keys(locales).length} locale(s).`);
}

try {
  build();
} catch (err) {
  console.error("Build failed:", err.message);
  process.exit(1);
}
