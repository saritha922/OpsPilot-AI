
const form = document.getElementById("analyze-form");
const resultPanel = document.getElementById("results");
const resultContent = document.getElementById("result-content");
const submitBtn = document.getElementById("submit-btn");
const demoBtn = document.getElementById("demo-btn");

const historyStatus = document.getElementById("history-status");
const historyList = document.getElementById("history-list");
const historyDetails = document.getElementById("history-details");
const historyDetailContent = document.getElementById(
  "history-detail-content"
);
const refreshHistoryBtn = document.getElementById(
  "refresh-history-btn"
);
const closeHistoryBtn = document.getElementById(
  "close-history-details"
);

// --------------------------------------------------
// Demo error
// --------------------------------------------------

demoBtn.addEventListener("click", () => {
  document.getElementById("log_text").value =
`2026-11-28 14:02:01 ERROR Database connection timeout
2026-11-28 14:02:03 ERROR Connection pool exhausted
2026-11-28 14:02:05 ERROR HTTP 500 Internal Server Error`;
});

// --------------------------------------------------
// Analyze incident
// --------------------------------------------------

form.addEventListener("submit", async (event) => {
  event.preventDefault();

  const formData = new FormData(form);
  const logText = String(formData.get("log_text") || "").trim();
  const logFile = formData.get("log_file");

  if (!logText && (!logFile || !logFile.name)) {
    alert("Paste logs or choose a file first.");
    return;
  }

  submitBtn.disabled = true;
  submitBtn.innerHTML =
    "Analyzing logs <span class='spinner'></span>";

  resultPanel.classList.remove("hidden");

  resultContent.innerHTML =
    "<p class='loading'>Reading logs and checking troubleshooting knowledge…</p>";

  try {
    const response = await fetch("/api/analyze", {
      method: "POST",
      body: formData
    });

    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.error || "Analysis failed");
    }

    renderResult(data);

    // Refresh history after a successful analysis
    await loadIncidentHistory();

  } catch (error) {
    resultContent.innerHTML =
      `<div class="error">${escapeHtml(error.message)}</div>`;
  } finally {
    submitBtn.disabled = false;
    submitBtn.innerHTML = "Analyze incident <span>→</span>";
  }
});

// --------------------------------------------------
// Render analysis result
// --------------------------------------------------

function renderResult(data) {
  const list = (items) =>
    (items || [])
      .map(item => `<li>${escapeHtml(String(item))}</li>`)
      .join("");

  const sources = (data.sources || [])
    .map(source => `<span>${escapeHtml(String(source))}</span>`)
    .join("");

  resultContent.innerHTML = `
    <div class="summary">
      ${escapeHtml(data.summary || "")}
    </div>

    <div class="metrics">
      <div class="metric">
        <small>SEVERITY</small>
        <strong class="severity ${escapeHtml(
          String(data.severity || "unknown").toLowerCase()
        )}">
          ${escapeHtml(data.severity || "Unknown")}
        </strong>
      </div>

      <div class="metric">
        <small>LIKELY CAUSE</small>
        <strong>${escapeHtml(data.likely_cause || "Unknown")}</strong>
      </div>
    </div>

    <div class="result-block">
      <h3>Evidence from logs</h3>
      <ul>${list(data.evidence)}</ul>
    </div>

    <div class="result-block">
      <h3>Suggested resolution steps</h3>
      <ol>${list(data.resolution_steps)}</ol>
    </div>

    <div class="result-block">
      <h3>Knowledge sources</h3>
      <div class="source-tags">
        ${sources || "<span>No matching source found</span>"}
      </div>
    </div>

    <div class="result-meta">
      Mode: ${escapeHtml(data.mode || "")}
      · ${escapeHtml(data.analyzed_at || "")}
    </div>

    ${
      data.notice
        ? `<div class="notice">${escapeHtml(data.notice)}</div>`
        : ""
    }
  `;
}

// --------------------------------------------------
// Load incident history
// --------------------------------------------------

async function loadIncidentHistory() {
  historyStatus.textContent = "Loading incident history...";
  historyList.innerHTML = "";

  try {
    const response = await fetch("/api/history");
    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.error || "Could not load incident history");
    }

    // Supports either a direct array or an object containing incidents
    const incidents = Array.isArray(data)
      ? data
      : data.incidents || data.history || [];

    if (!incidents.length) {
      historyStatus.textContent = "No incidents saved yet.";
      return;
    }

    historyStatus.textContent =
      `${incidents.length} recent incident(s)`;

    historyList.innerHTML = incidents.map((incident) => {
      const id = incident.id ?? incident.incident_id;
      const severity = incident.severity || "Unknown";
      const summary = incident.summary || "Incident analysis";
      const analyzedAt = incident.analyzed_at || "Date unavailable";

      return `
        <article class="history-item">
          <div class="history-item-main">
            <span class="severity ${escapeHtml(
              String(severity).toLowerCase()
            )}">
              ${escapeHtml(severity)}
            </span>

            <strong>${escapeHtml(summary)}</strong>

            <small>${escapeHtml(analyzedAt)}</small>
          </div>

          <button
            type="button"
            class="view-incident-btn"
            data-incident-id="${escapeHtml(String(id ?? ""))}"
          >
            View details →
          </button>
        </article>
      `;
    }).join("");

  } catch (error) {
    historyStatus.textContent =
      "Unable to load incident history.";

    historyList.innerHTML =
      `<div class="error">${escapeHtml(error.message)}</div>`;
  }
}

// --------------------------------------------------
// View saved incident details
// --------------------------------------------------

historyList.addEventListener("click", async (event) => {
  const button = event.target.closest(".view-incident-btn");

  if (!button) return;

  const incidentId = button.dataset.incidentId;

  if (!incidentId) {
    alert("Incident ID is missing.");
    return;
  }

  historyDetails.classList.remove("hidden");

  historyDetailContent.innerHTML =
    "<p class='loading'>Loading incident details...</p>";

  try {
    const response = await fetch(
      `/api/history/${encodeURIComponent(incidentId)}`
    );

    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.error || "Could not load incident details");
    }

    // Some APIs wrap the report inside a report property
    const report = data.report || data;

    renderHistoryDetails(report);

    historyDetails.scrollIntoView({
      behavior: "smooth",
      block: "start"
    });

  } catch (error) {
    historyDetailContent.innerHTML =
      `<div class="error">${escapeHtml(error.message)}</div>`;
  }
});

// --------------------------------------------------
// Render saved incident report
// --------------------------------------------------

function renderHistoryDetails(data) {
  const list = (items) =>
    (items || [])
      .map(item => `<li>${escapeHtml(String(item))}</li>`)
      .join("");

  historyDetailContent.innerHTML = `
    <div class="summary">
      ${escapeHtml(data.summary || "Saved incident report")}
    </div>

    <div class="metrics">
      <div class="metric">
        <small>SEVERITY</small>
        <strong class="severity ${escapeHtml(
          String(data.severity || "unknown").toLowerCase()
        )}">
          ${escapeHtml(data.severity || "Unknown")}
        </strong>
      </div>

      <div class="metric">
        <small>LIKELY CAUSE</small>
        <strong>${escapeHtml(data.likely_cause || "Unknown")}</strong>
      </div>
    </div>

    <div class="result-block">
      <h3>Evidence from logs</h3>
      <ul>${list(data.evidence)}</ul>
    </div>

    <div class="result-block">
      <h3>Suggested resolution steps</h3>
      <ol>${list(data.resolution_steps)}</ol>
    </div>

    <div class="result-meta">
      ${escapeHtml(data.mode || "")}
      · ${escapeHtml(data.analyzed_at || "")}
    </div>
  `;
}

// --------------------------------------------------
// History buttons
// --------------------------------------------------

refreshHistoryBtn.addEventListener("click", loadIncidentHistory);

closeHistoryBtn.addEventListener("click", () => {
  historyDetails.classList.add("hidden");
});

// --------------------------------------------------
// HTML escaping
// --------------------------------------------------

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, character => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;"
  }[character]));
}

// Load history when the page opens
loadIncidentHistory();
