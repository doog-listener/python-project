/*
 * history_detail.js
 * Loads a single saved review (GET /api/history/<id>/) and renders it the
 * same way the live review page does, plus original-code viewing and
 * download/copy/compare actions.
 */

requireAuth();

async function loadDetail() {
  const container = document.getElementById("detailContainer");
  try {
    const review = await api(`/history/${REVIEW_ID}/`);
    container.innerHTML = `
      <div class="card p-3 p-md-4">
        <div class="d-flex justify-content-between align-items-start flex-wrap gap-2 mb-3">
          <div>
            <h4 class="fw-bold mb-1">${escapeHtml(review.title)}</h4>
            <span class="badge badge-lang text-uppercase me-2">${escapeHtml(review.language)}</span>
            <span class="text-secondary small">${new Date(review.created_at).toLocaleString()}</span>
          </div>
          <span class="score-badge">${review.score} / 10</span>
        </div>

        <div class="btn-toolbar gap-2 mb-3">
          <button class="btn btn-sm btn-outline-secondary" onclick='copyToClipboard(${JSON.stringify(review.ai_response)}, "AI review copied!")'><i class="bi bi-clipboard"></i> Copy Review</button>
          <button class="btn btn-sm btn-outline-secondary" id="downloadMdBtn"><i class="bi bi-filetype-md"></i> Markdown</button>
          <button class="btn btn-sm btn-outline-secondary" id="downloadPdfBtn"><i class="bi bi-file-earmark-pdf"></i> PDF</button>
          <button class="btn btn-sm btn-outline-secondary" data-bs-toggle="collapse" data-bs-target="#originalCodeCollapse"><i class="bi bi-code"></i> View Original Code</button>
        </div>

        <div class="collapse mb-3" id="originalCodeCollapse">
          <pre><code class="hljs" id="originalCodeBlock"></code></pre>
        </div>

        <div class="ai-response" id="aiResponse"></div>
      </div>
    `;

    document.getElementById("originalCodeBlock").textContent = review.original_code;
    hljs.highlightElement(document.getElementById("originalCodeBlock"));

    const target = document.getElementById("aiResponse");
    target.innerHTML = marked.parse(review.ai_response || "");
    target.querySelectorAll("pre code").forEach(b => hljs.highlightElement(b));

    document.getElementById("downloadMdBtn").addEventListener("click", () => downloadViaFetch("markdown"));
    document.getElementById("downloadPdfBtn").addEventListener("click", () => downloadViaFetch("pdf"));
  } catch (err) {
    container.innerHTML = `<div class="alert alert-danger">${escapeHtml(err.message || "Could not load this review.")}</div>`;
  }
}

async function downloadViaFetch(type) {
  try {
    const ext = type === "pdf" ? "pdf" : "md";
    const mime = type === "pdf" ? "application/pdf" : "text/markdown";
    const res = await fetch(`${API_BASE}/history/${REVIEW_ID}/download/${type}/`, {
      headers: { Authorization: `Bearer ${getAccessToken()}` },
    });
    if (!res.ok) throw new Error("Download failed.");
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url; a.download = `review_${REVIEW_ID}.${ext}`; a.click();
    URL.revokeObjectURL(url);
  } catch (err) {
    showToast(err.message, "error");
  }
}

document.addEventListener("DOMContentLoaded", loadDetail);
