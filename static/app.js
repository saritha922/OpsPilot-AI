
const form = document.getElementById("analyze-form");
const resultPanel = document.getElementById("results");
const resultContent = document.getElementById("result-content");
const submitBtn = document.getElementById("submit-btn");
const demoBtn = document.getElementById("demo-btn");

const projectNameInput = document.getElementById("project_name");
const toggleHistoryBtn = document.getElementById("toggle-history-btn");


// --------------------------------------------------
// Open separate History page
// --------------------------------------------------

if (toggleHistoryBtn) {
  toggleHistoryBtn.addEventListener("click", () => {
    window.location.href = "/history";
  });
}


// --------------------------------------------------
// Demo error
// --------------------------------------------------

if (demoBtn) {
  demoBtn.addEventListener("click", () => {
    if (projectNameInput) {
      projectNameInput.value = "Database Demo";
    }

    document.getElementById("log_text").value =
`2026-11-28 14:02:01 ERROR Database connection timeout
2026-11-28 14:02:03 ERROR Connection pool exhausted
2026-11-28 14:02:05 ERROR HTTP 500 Internal Server Error`;
  });
}


// --------------------------------------------------
// Analyze incident
// --------------------------------------------------

if (form) {
  form.addEventListener("submit", async (event) => {
    event.preventDefault();

    const formData = new FormData(form);

    const projectName = String(
      formData.get("project_name") || ""
    ).trim();

    const logText = String(
      formData.get("log_text") || ""
    ).trim();

    const logFile = formData.get("log_file");

    if (!projectName) {
      alert("Please enter a project name.");

      if (projectNameInput) {
        projectNameInput.focus();
      }

      return;
    }

    if (!logText && (!logFile || !logFile.name)) {
      alert("Paste logs or choose a file first.");
      return;
    }

    submitBtn.disabled = true;

    submitBtn.innerHTML =
      "Analyzing logs <span class='spinner'></span>";

    resultPanel.classList.remove("hidden");

    resultContent.innerHTML =
      "<p class='loading'>Analyzing logs and checking troubleshooting knowledge...</p>";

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

    } catch (error) {
      resultContent.innerHTML =
        `<div class="error">${escapeHtml(error.message)}</div>`;

    } finally {
      submitBtn.disabled = false;

      submitBtn.innerHTML =
        "Analyze incident <span>→</span>";
    }
  });
}


// --------------------------------------------------
// Render analysis result
// --------------------------------------------------

function renderResult(data) {
  const list = (items) =>
    (items || [])
      .map(item => `<li>${escapeHtml(String(item))}</li>`)
      .join("");

  const sources = (data.sources || [])
    .map(source =>
      `<span>${escapeHtml(String(source))}</span>`
    )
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

        <strong>
          ${escapeHtml(data.likely_cause || "Unknown")}
        </strong>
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

    ${
      data.history_notice
        ? `<div class="notice">${escapeHtml(data.history_notice)}</div>`
        : ""
    }
  `;
}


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
