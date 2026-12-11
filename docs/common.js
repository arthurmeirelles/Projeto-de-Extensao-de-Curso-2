// ---------------------------------------------
// Shared across pages that talk to the backend.
// Load before any page script that uses these.
// ---------------------------------------------

// Where the FastAPI backend runs. Change it here, once.
const API_BASE_URL = "https://projeto-de-extensao-de-curso-2-api.onrender.com";

function escapeHtml(value) {
  return String(value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

// FastAPI returns `detail` as a string for HTTPException but as a list
// of {msg, loc, ...} objects for 422 validation errors.
function errorMessageFrom(body, status) {
  const detail = body && body.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail.length) {
    return detail.map((d) => d.msg || JSON.stringify(d)).join("; ");
  }
  return `HTTP ${status}`;
}
