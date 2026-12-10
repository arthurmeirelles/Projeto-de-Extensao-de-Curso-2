// ---------------------------------------------
// Mock auth (placeholder)
//
// There's no real login yet, so this file just fakes a logged-in user
// and gives every page the same hooks to swap for real auth later.
// ---------------------------------------------

const AUTH_STORAGE_KEY = "hr_session";

const mockUser = {
  name: "Alex Rowen",
  firstName: "Alex",
  role: "HR Administrator",
};

function getCurrentUser() {
  // TODO: once login.html + a real session exist, read it here instead, e.g.:
  // const session = JSON.parse(sessionStorage.getItem(AUTH_STORAGE_KEY));
  // return session ? session.user : null;
  return mockUser;
}

function logout() {
  // TODO: clear the real session/token once auth exists, e.g.:
  // sessionStorage.removeItem(AUTH_STORAGE_KEY);
  window.location.href = "login.html";
}

/*
  TODO — page guard, once login.html exists.
  Uncomment on every page that should require a session:

  if (!sessionStorage.getItem(AUTH_STORAGE_KEY)) {
    window.location.href = "login.html";
  }
*/

function renderUserChip() {
  const user = getCurrentUser();
  if (!user) return;

  const nameEl = document.getElementById("userName");
  const avatarEl = document.getElementById("userAvatar");

  if (nameEl) nameEl.textContent = user.name;
  if (avatarEl) {
    avatarEl.textContent = user.name
      .split(" ")
      .map((part) => part[0])
      .join("");
  }
}

document.addEventListener("DOMContentLoaded", () => {
  renderUserChip();

  const logoutBtn = document.getElementById("logoutBtn");
  if (logoutBtn) logoutBtn.addEventListener("click", logout);
});
