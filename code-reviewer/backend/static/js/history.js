/*
 * history.js
 * Loads the user's review history with search, language filter, ordering,
 * and pagination (uses DRF's built-in PageNumberPagination on the backend).
 */

requireAuth();

let currentPage = 1;
let debounceTimer = null;

function buildQuery() {
  const params = new URLSearchParams();
  params.set("page", currentPage);
  const search = document.getElementById("searchInput").value.trim();
  const language = document.getElementById("languageFilter").value;
  const ordering = document.getElementById("orderingFilter").value;
  if (search) params.set("search", search);
  if (language) params.set("language", language);
  if (ordering) params.set("ordering", ordering);
  return params.toString();
}

async function loadHistory() {
  const tbody = document.getElementById("historyTableBody");
  tbody.innerHTML = `<tr><td colspan="5" class="text-center text-secondary py-4">Loading...</td></tr>`;
  try {
    const data = await api(`/history/?${buildQuery()}`);
    renderTable(data.results);
    renderPagination(data.count);
  } catch (err) {
    tbody.innerHTML = `<tr><td colspan="5" class="text-center text-danger py-4">${escapeHtml(err.message)}</td></tr>`;
  }
}

function renderTable(reviews) {
  const tbody = document.getElementById("historyTableBody");
  if (!reviews.length) {
    tbody.innerHTML = `<tr><td colspan="5" class="text-center text-secondary py-4">No reviews found.</td></tr>`;
    return;
  }
  tbody.innerHTML = reviews.map(r => `
    <tr class="history-row" onclick="window.location='/history/${r.id}/'">
      <td>${escapeHtml(r.title)}</td>
      <td><span class="badge badge-lang text-uppercase">${escapeHtml(r.language)}</span></td>
      <td><strong>${r.score}</strong>/10</td>
      <td class="text-secondary">${new Date(r.created_at).toLocaleDateString()}</td>
      <td class="text-end" onclick="event.stopPropagation()">
        <button class="btn btn-sm btn-outline-danger" onclick="deleteReview(${r.id})"><i class="bi bi-trash"></i></button>
      </td>
    </tr>
  `).join("");
}

function renderPagination(totalCount) {
  const pageSize = 10;
  const totalPages = Math.max(1, Math.ceil(totalCount / pageSize));
  const pagination = document.getElementById("pagination");
  let html = "";
  for (let i = 1; i <= totalPages; i++) {
    html += `<li class="page-item ${i === currentPage ? "active" : ""}">
      <button class="page-link" onclick="goToPage(${i})">${i}</button>
    </li>`;
  }
  pagination.innerHTML = html;
}

function goToPage(page) {
  currentPage = page;
  loadHistory();
}

async function deleteReview(id) {
  if (!confirm("Delete this review permanently?")) return;
  try {
    await api(`/history/${id}/`, { method: "DELETE" });
    showToast("Review deleted.", "success");
    loadHistory();
  } catch (err) {
    showToast(err.message || "Could not delete review.", "error");
  }
}

["searchInput"].forEach(id => {
  document.getElementById(id).addEventListener("input", () => {
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(() => { currentPage = 1; loadHistory(); }, 400);
  });
});
["languageFilter", "orderingFilter"].forEach(id => {
  document.getElementById(id).addEventListener("change", () => { currentPage = 1; loadHistory(); });
});

document.addEventListener("DOMContentLoaded", loadHistory);
