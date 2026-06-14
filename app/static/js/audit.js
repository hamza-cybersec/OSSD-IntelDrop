// Audit console & company-page actions
// Owner: Haider Sohail (Front-End UI & UX Engineer)

async function post(url, body) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body || {}),
  });
  const data = await res.json().catch(() => ({}));
  return { ok: res.ok, status: res.status, data };
}

function feedback(id, message, tone) {
  const el = document.getElementById(id);
  if (!el) return;
  el.textContent = message;
  el.style.color = tone === "error" ? "#ff6b6b" : tone === "ok" ? "#46d39a" : "#7d8aa3";
}

async function runScan(id, kind, feedbackId) {
  const endpoint = kind === "wayback"
    ? `/api/companies/${id}/backfill`
    : `/api/companies/${id}/audit`;
  feedback(feedbackId, kind === "wayback" ? "Querying the Wayback Machine…" : "Scanning live page…");
  const { ok, data } = await post(endpoint);
  if (ok) {
    feedback(feedbackId, data.summary || "Done.", data.has_changes ? "ok" : null);
    setTimeout(() => location.reload(), 1400);
  } else {
    feedback(feedbackId, data.error || "Run failed.", "error");
  }
}

// --- audit console page ---
const liveBtn = document.getElementById("run-live");
const waybackBtn = document.getElementById("run-wayback");
const targetSelect = document.getElementById("audit-target");
if (liveBtn && targetSelect) {
  liveBtn.addEventListener("click", () => runScan(targetSelect.value, "live", "console-feedback"));
}
if (waybackBtn && targetSelect) {
  waybackBtn.addEventListener("click", () => runScan(targetSelect.value, "wayback", "console-feedback"));
}

// --- company detail page buttons ---
document.querySelectorAll("[data-audit]").forEach((btn) => {
  btn.addEventListener("click", () => runScan(btn.getAttribute("data-audit"), "live", "action-feedback"));
});
document.querySelectorAll("[data-backfill]").forEach((btn) => {
  btn.addEventListener("click", () => runScan(btn.getAttribute("data-backfill"), "wayback", "action-feedback"));
});
