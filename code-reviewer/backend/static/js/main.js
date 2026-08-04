/*
 * main.js
 * ---------------------------------------------------------------------
 * WHAT THIS FILE DOES (plain English):
 * This is the shared "toolbox" loaded on every page. It handles:
 *   1. api()          - a wrapper around fetch() that automatically attaches
 *                        the JWT access token, and auto-refreshes it if expired.
 *   2. Auth state      - checks if a user is logged in and shows/hides navbar links.
 *   3. Dark mode toggle - saves preference and swaps Bootstrap's theme attribute.
 *   4. Toast notifications - small popup messages (success/error/info).
 *   5. Loading overlay - the spinner shown while the AI is "thinking".
 *   6. Logout button handler.
 *
 * Every other page-specific JS file (review.js, history.js, auth.js, profile.js)
 * relies on the functions defined here.
 * ---------------------------------------------------------------------
 */

const API_BASE = "/api";

// -------------------------------------------------------------------------
// TOKEN STORAGE
// -------------------------------------------------------------------------
// We store JWT tokens in localStorage. This is simple and works well for a
// single-page-ish app like this one. (For extremely high-security apps you
// might use httpOnly cookies instead, but that requires extra CSRF wiring.)
function getAccessToken() { return localStorage.getItem("access_token"); }
function getRefreshToken() { return localStorage.getItem("refresh_token"); }

function setTokens({ access, refresh }) {
  if (access) localStorage.setItem("access_token", access);
  if (refresh) localStorage.setItem("refresh_token", refresh);
}

function clearTokens() {
  localStorage.removeItem("access_token");
  localStorage.removeItem("refresh_token");
}

function isLoggedIn() {
  return !!getAccessToken();
}

// -------------------------------------------------------------------------
// API WRAPPER
// -------------------------------------------------------------------------
/**
 * api(path, options) - calls /api/<path> and returns parsed JSON.
 * Automatically:
 *   - adds "Authorization: Bearer <token>" header if logged in
 *   - retries ONCE with a refreshed access token if the server says 401
 *   - throws an Error with a readable message on failure
 */
async function api(path, options = {}) {
  const doFetch = async () => {
    const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
    const token = getAccessToken();
    if (token) headers["Authorization"] = `Bearer ${token}`;
    return fetch(`${API_BASE}${path}`, { ...options, headers });
  };

  let response = await doFetch();

  // Access token expired? Try to silently refresh it once.
  if (response.status === 401 && getRefreshToken() && path !== "/login/refresh/") {
    const refreshed = await tryRefreshToken();
    if (refreshed) response = await doFetch();
  }

  let data = null;
  try { data = await response.json(); } catch (_) { /* no JSON body */ }

  if (!response.ok) {
    const message = extractErrorMessage(data) || `Request failed (${response.status})`;
    const err = new Error(message);
    err.status = response.status;
    err.data = data;
    throw err;
  }
  return data;
}

function extractErrorMessage(data) {
  if (!data) return null;
  if (typeof data.detail === "string") return data.detail;
  if (data.detail && typeof data.detail === "object") {
    const firstKey = Object.keys(data.detail)[0];
    const val = data.detail[firstKey];
    return Array.isArray(val) ? `${firstKey}: ${val[0]}` : String(val);
  }
  if (data.error && typeof data.error === "string") return data.error;
  return null;
}

async function tryRefreshToken() {
  try {
    const res = await fetch(`${API_BASE}/login/refresh/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh: getRefreshToken() }),
    });
    if (!res.ok) throw new Error("refresh failed");
    const data = await res.json();
    setTokens({ access: data.access });
    return true;
  } catch (_) {
    clearTokens();
    return false;
  }
}

// -------------------------------------------------------------------------
// NAVBAR / AUTH STATE
// -------------------------------------------------------------------------
function refreshNavbar() {
  const guestNav = document.getElementById("guestNav");
  const userNav = document.getElementById("userNav");
  const authedLinks = document.getElementById("authedNav");
  if (!guestNav || !userNav) return;

  if (isLoggedIn()) {
    guestNav.style.display = "none";
    userNav.style.display = "block";
    if (authedLinks) authedLinks.style.display = "flex";
  } else {
    guestNav.style.display = "block";
    userNav.style.display = "none";
    if (authedLinks) authedLinks.style.display = "none";
  }
}

/** Call at the top of any page that REQUIRES login. Redirects to /login/ if not authed. */
function requireAuth() {
  if (!isLoggedIn()) {
    window.location.href = "/login/";
  }
}

document.getElementById("logoutBtn")?.addEventListener("click", async () => {
  try {
    await api("/logout/", { method: "POST", body: JSON.stringify({ refresh: getRefreshToken() }) });
  } catch (_) { /* even if this fails, clear local tokens anyway */ }
  clearTokens();
  showToast("Logged out successfully.", "success");
  setTimeout(() => (window.location.href = "/login/"), 600);
});

// -------------------------------------------------------------------------
// DARK MODE
// -------------------------------------------------------------------------
function applyTheme(theme) {
  document.documentElement.setAttribute("data-bs-theme", theme);
  const icon = document.querySelector("#darkModeToggle i");
  if (icon) icon.className = theme === "dark" ? "bi bi-moon-stars-fill" : "bi bi-sun-fill";
}

function initDarkMode() {
  const saved = localStorage.getItem("theme") || "dark";
  applyTheme(saved);
  document.getElementById("darkModeToggle")?.addEventListener("click", () => {
    const current = document.documentElement.getAttribute("data-bs-theme");
    const next = current === "dark" ? "light" : "dark";
    localStorage.setItem("theme", next);
    applyTheme(next);
  });
}

// -------------------------------------------------------------------------
// TOAST NOTIFICATIONS
// -------------------------------------------------------------------------
function showToast(message, type = "info") {
  const colors = { success: "text-bg-success", error: "text-bg-danger", info: "text-bg-primary", warning: "text-bg-warning" };
  const container = document.getElementById("toastContainer");
  if (!container) { alert(message); return; }

  const el = document.createElement("div");
  el.className = `toast align-items-center ${colors[type] || colors.info} border-0`;
  el.setAttribute("role", "alert");
  el.innerHTML = `
    <div class="d-flex">
      <div class="toast-body">${message}</div>
      <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
    </div>`;
  container.appendChild(el);
  const toast = new bootstrap.Toast(el, { delay: 4000 });
  toast.show();
  el.addEventListener("hidden.bs.toast", () => el.remove());
}

// -------------------------------------------------------------------------
// LOADING OVERLAY
// -------------------------------------------------------------------------
function showLoading(text = "Analyzing your code with AI...") {
  const overlay = document.getElementById("loadingOverlay");
  const label = document.getElementById("loadingText");
  if (label) label.textContent = text;
  overlay?.classList.remove("d-none");
}
function hideLoading() {
  document.getElementById("loadingOverlay")?.classList.add("d-none");
}

// -------------------------------------------------------------------------
// MISC HELPERS
// -------------------------------------------------------------------------
function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}

function copyToClipboard(text, successMessage = "Copied to clipboard!") {
  navigator.clipboard.writeText(text)
    .then(() => showToast(successMessage, "success"))
    .catch(() => showToast("Could not copy to clipboard.", "error"));
}

function downloadTextFile(filename, content, mime = "text/plain") {
  const blob = new Blob([content], { type: mime });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

// -------------------------------------------------------------------------
// INIT (runs on every page)
// -------------------------------------------------------------------------
document.addEventListener("DOMContentLoaded", () => {
  initDarkMode();
  refreshNavbar();
});
