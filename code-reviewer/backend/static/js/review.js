/*
 * review.js
 * Powers the "Submit Code for AI Review" page:
 *   - sends the pasted code + selected language to POST /api/review/
 *   - renders the returned Markdown AI response with syntax highlighting
 *   - wires up Copy / Download Markdown / Download PDF / Compare buttons
 */

requireAuth();

let currentReview = null; // holds the last review returned by the API

const codeEditor = document.getElementById("codeEditor");
const charCount = document.getElementById("charCount");

codeEditor.addEventListener("input", () => {
  charCount.textContent = `${codeEditor.value.length} characters`;
});

document.getElementById("submitReviewBtn").addEventListener("click", async () => {
  const language = document.getElementById("languageSelect").value;
  const code = codeEditor.value;

  if (!code.trim()) {
    showToast("Please paste some code first.", "warning");
    return;
  }

  showLoading("Analyzing your code with AI... this can take a few seconds.");
  try {
    const review = await api("/review/", {
      method: "POST",
      body: JSON.stringify({ language, code }),
    });
    currentReview = review;
    renderReview(review);
    showToast("Review complete!", "success");
  } catch (err) {
    showToast(err.message || "Something went wrong generating the review.", "error");
  } finally {
    hideLoading();
  }
});

function renderReview(review) {
  document.getElementById("emptyState").style.display = "none";
  const card = document.getElementById("resultCard");
  card.style.display = "block";

  document.getElementById("scoreBadge").textContent = `${review.score} / 10`;
  document.getElementById("confidenceLabel").textContent = `${review.ai_confidence}%`;
  document.getElementById("confidenceFill").style.width = `${review.ai_confidence}%`;

  // marked.js converts the AI's Markdown response into safe-ish HTML.
  const html = marked.parse(review.ai_response || "");
  const target = document.getElementById("aiResponse");
  target.innerHTML = html;

  // Re-run syntax highlighting on any fenced code blocks in the response.
  target.querySelectorAll("pre code").forEach((block) => hljs.highlightElement(block));
}

document.getElementById("copyResponseBtn").addEventListener("click", () => {
  if (!currentReview) return;
  copyToClipboard(currentReview.ai_response, "AI review copied to clipboard!");
});

document.getElementById("downloadMdBtn").addEventListener("click", () => {
  if (!currentReview) return;
  const content = `# Code Review Report\n\n**Language:** ${currentReview.language}\n**Score:** ${currentReview.score}/10\n\n## Original Code\n\n\`\`\`${currentReview.language}\n${currentReview.original_code}\n\`\`\`\n\n${currentReview.ai_response}`;
  downloadTextFile(`review_${currentReview.id}.md`, content, "text/markdown");
});

document.getElementById("downloadPdfBtn").addEventListener("click", async () => {
  if (!currentReview) return;
  try {
    const token = getAccessToken();
    const res = await fetch(`${API_BASE}/history/${currentReview.id}/download/pdf/`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    if (!res.ok) throw new Error("Could not generate PDF.");
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url; a.download = `review_${currentReview.id}.pdf`; a.click();
    URL.revokeObjectURL(url);
  } catch (err) {
    showToast(err.message, "error");
  }
});

document.getElementById("compareBtn").addEventListener("click", () => {
  if (!currentReview) return;
  const orig = document.getElementById("compareOriginal");
  const refactored = document.getElementById("compareRefactored");
  orig.textContent = currentReview.original_code;
  refactored.textContent = currentReview.refactored_code || "(No refactored code returned)";
  hljs.highlightElement(orig);
  hljs.highlightElement(refactored);
});
