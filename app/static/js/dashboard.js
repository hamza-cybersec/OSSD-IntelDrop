// Dashboard interactions
// Owner: Haider Sohail (Front-End UI & UX Engineer)
// Talks to the JSON API built by Hamiz Ahmed Khan.

async function postJSON(url, body) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body || {}),
  });
  const data = await res.json().catch(() => ({}));
  return { ok: res.ok, status: res.status, data };
}

function setText(el, message, tone) {
  if (!el) return;
  el.textContent = message;
  el.style.color = tone === "error" ? "#ff6b6b" : tone === "ok" ? "#46d39a" : "#7d8aa3";
}

// --- add a company to the watchlist ---
const addBtn = document.getElementById("add-company");
if (addBtn) {
  addBtn.addEventListener("click", async () => {
    const name = document.getElementById("new-name").value.trim();
    const url = document.getElementById("new-url").value.trim();
    const feedback = document.getElementById("add-feedback");

    if (!name || !url) {
      setText(feedback, "Enter both a name and a URL.", "error");
      return;
    }
    addBtn.disabled = true;
    setText(feedback, "Adding…");
    const { ok, data } = await postJSON("/api/companies", { name, url });
    addBtn.disabled = false;

    if (ok) {
      setText(feedback, "Added. Reloading…", "ok");
      setTimeout(() => location.reload(), 600);
    } else {
      setText(feedback, data.error || "Could not add company.", "error");
    }
  });
}

// --- run a scan from any [data-audit] button ---
document.querySelectorAll("[data-audit]").forEach((btn) => {
  btn.addEventListener("click", async () => {
    const id = btn.getAttribute("data-audit");
    const original = btn.textContent;
    btn.disabled = true;
    btn.textContent = "Scanning…";
    const { ok, data } = await postJSON(`/api/companies/${id}/audit`);
    btn.disabled = false;
    btn.textContent = original;

    const feedback = document.getElementById("add-feedback");
    if (ok) {
      setText(feedback, data.summary || "Scan complete.", data.has_changes ? "ok" : null);
      setTimeout(() => location.reload(), 1200);
    } else {
      setText(feedback, data.error || "Scan failed.", "error");
    }
  });
});


// --- filter the change feed by severity (Haider Sohail) ---
const filterBar = document.getElementById("severity-filter");
if (filterBar) {
  const cards = Array.from(document.querySelectorAll("#change-list .change-card"));
  const noMatch = document.getElementById("no-match");

  filterBar.querySelectorAll(".filter-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      const filter = chip.getAttribute("data-filter");

      // highlight the active chip
      filterBar.querySelectorAll(".filter-chip").forEach((c) => c.classList.remove("filter-active"));
      chip.classList.add("filter-active");

      // show or hide each change card based on its severity
      let visible = 0;
      cards.forEach((card) => {
        const match = filter === "all" || card.getAttribute("data-severity") === filter;
        card.style.display = match ? "" : "none";
        if (match) visible++;
      });

      if (noMatch) noMatch.classList.toggle("hidden", visible !== 0);
    });
  });
}