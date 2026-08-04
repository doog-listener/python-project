/*
 * dashboard.js
 * Loads /api/dashboard/ and /api/profile/, then paints the dashboard cards,
 * recent reviews list, and language breakdown bars.
 */

requireAuth();

async function loadDashboard() {
  try {
    const [stats, profile] = await Promise.all([api("/dashboard/"), api("/profile/")]);

    document.getElementById("welcomeName").textContent = profile.username;
    document.getElementById("statTotal").textContent = stats.total_reviews;
    document.getElementById("statAvg").textContent = stats.total_reviews ? `${stats.average_score} / 10` : "-";
    document.getElementById("statFavLang").textContent = stats.favorite_language || "None yet";
    document.getElementById("statLast").textContent = stats.recent_reviews.length
      ? new Date(stats.recent_reviews[0].created_at).toLocaleDateString()
      : "No reviews yet";

    renderRecentReviews(stats.recent_reviews);
    renderLanguageBreakdown(stats.language_breakdown, stats.total_reviews);
  } catch (err) {
    showToast(err.message || "Could not load dashboard.", "error");
  }
}

function renderRecentReviews(reviews) {
  const container = document.getElementById("recentReviews");
  if (!reviews.length) {
    container.innerHTML = `<p class="text-secondary text-center py-4">No reviews yet. <a href="/review/">Submit your first one!</a></p>`;
    return;
  }
  container.innerHTML = reviews.map(r => `
    <a href="/history/${r.id}/" class="list-group-item list-group-item-action d-flex justify-content-between align-items-center bg-transparent">
      <div>
        <span class="badge badge-lang text-uppercase me-2">${escapeHtml(r.language)}</span>
        ${escapeHtml(r.title)}
        <div class="small text-secondary">${new Date(r.created_at).toLocaleString()}</div>
      </div>
      <span class="score-badge">${r.score}/10</span>
    </a>
  `).join("");
}

function renderLanguageBreakdown(breakdown, total) {
  const container = document.getElementById("langBreakdown");
  if (!breakdown.length) {
    container.innerHTML = `<p class="text-secondary text-center py-4">No data yet.</p>`;
    return;
  }
  container.innerHTML = breakdown.map(item => {
    const pct = total ? Math.round((item.count / total) * 100) : 0;
    return `
      <div class="mb-3">
        <div class="d-flex justify-content-between small mb-1">
          <span class="text-capitalize fw-semibold">${escapeHtml(item.language)}</span>
          <span>${item.count} review${item.count !== 1 ? "s" : ""} (${pct}%)</span>
        </div>
        <div class="quality-meter"><div class="fill" style="width:${pct}%"></div></div>
      </div>`;
  }).join("");
}

document.addEventListener("DOMContentLoaded", loadDashboard);
