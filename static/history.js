
const historyStatus = document.getElementById("history-status");
const historyList = document.getElementById("history-list");

const refreshHistoryBtn = document.getElementById("refresh-history-btn");
const backHistoryBtn = document.getElementById("back-history-btn");

const historyDetails = document.getElementById("history-details");
const historyDetailContent = document.getElementById("history-detail-content");
const closeHistoryDetailsBtn = document.getElementById("close-history-details");


// Back to main workspace
backHistoryBtn.addEventListener("click", () => {
    window.location.href = "/";
});


// Refresh history
refreshHistoryBtn.addEventListener("click", loadIncidentHistory);


// Close full report
closeHistoryDetailsBtn.addEventListener("click", () => {
    historyDetails.classList.add("hidden");
});


// Load saved incidents
async function loadIncidentHistory() {
    historyStatus.textContent = "Loading incident history...";
    historyList.innerHTML = "";

    try {
        const response = await fetch("/api/history");
        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Unable to load history");
        }

        const incidents = Array.isArray(data)
            ? data
            : data.incidents || data.history || [];

        if (incidents.length === 0) {
            historyStatus.textContent = "No incidents saved yet.";
            return;
        }

        historyStatus.textContent =
            `${incidents.length} saved incident(s)`;

        incidents.forEach(incident => {
            historyList.appendChild(createIncidentCard(incident));
        });

    } catch (error) {
        historyStatus.textContent =
            "Could not load history: " + error.message;
    }
}



 // Create individual incident card

function createIncidentCard(incident) {
    const card = document.createElement("article");
    card.className = "history-item";

    const projectName =
        incident.project_name || "Untitled project";

    const timestamp =
        incident.analyzed_at ||
        incident.created_at ||
        incident.timestamp ||
        "Time not available";

    const logs =
        incident.log_text ||
        "Original logs are not available for this older incident.";

    const steps = incident.resolution_steps || [];

    card.innerHTML = `
        <div class="history-item-main">

            <div class="history-card-heading">
                <h2>${escapeHtml(projectName)}</h2>
                <p>${escapeHtml(timestamp)}</p>
            </div>

            <div class="history-log-block">
                <h3>Error logs</h3>
                <pre>${escapeHtml(logs)}</pre>
            </div>

            <div class="history-suggestions">
                <h3>Suggested solutions</h3>
                ${
                    steps.length
                        ? `<ol>${steps.map(step =>
                            `<li>${escapeHtml(step)}</li>`
                          ).join("")}</ol>`
                        : "<p>No suggestions saved.</p>"
                }
            </div>

            <div class="history-card-actions">
                <button class="history-action-btn view-incident-btn">
                    View full report
                </button>

                <button class="delete-incident-btn">
                    Delete
                </button>
            </div>

            <div class="incident-inline-report hidden"></div>

        </div>
    `;

    const reportContainer =
        card.querySelector(".incident-inline-report");

    const viewButton =
        card.querySelector(".view-incident-btn");

    const deleteButton =
        card.querySelector(".delete-incident-btn");

    viewButton.addEventListener("click", async () => {
        if (!reportContainer.classList.contains("hidden")) {
            reportContainer.classList.add("hidden");
            viewButton.textContent = "View full report";
            return;
        }

        await viewIncidentDetails(
            incident.id,
            reportContainer
        );

        reportContainer.classList.remove("hidden");
        viewButton.textContent = "Hide full report";
    });

    deleteButton.addEventListener("click", async () => {
        await deleteIncident(incident.id, card, deleteButton);
    });

    return card;
}



async function deleteIncident(incidentId, card, button) {
    const confirmed = confirm(
        "Are you sure you want to delete this incident from history?"
    );

    if (!confirmed) {
        return;
    }

    button.disabled = true;
    button.textContent = "Deleting...";

    try {
        const response = await fetch(
            `/api/history/${encodeURIComponent(incidentId)}`,
            {
                method: "DELETE"
            }
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Could not delete incident");
        }

        card.remove();

        const remainingCards =
            historyList.querySelectorAll(".history-item").length;

        historyStatus.textContent =
            `${remainingCards} saved incident(s)`;

        if (remainingCards === 0) {
            historyStatus.textContent = "No incidents saved yet.";
        }

    } catch (error) {
        alert(error.message);

        button.disabled = false;
        button.textContent = "Delete";
    }
}



// Load full report inside the same incident card
async function viewIncidentDetails(incidentId, container) {
    container.innerHTML =
        "<p>Loading full report...</p>";

    try {
        const response = await fetch(
            `/api/history/${encodeURIComponent(incidentId)}`
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Could not load report");
        }

        const report = data.report || data;

        const evidence = report.evidence || [];
        const steps = report.resolution_steps || [];
        const sources = report.sources || [];

        container.innerHTML = `
            <div class="history-readable-report">

                <h3>Full incident report</h3>

                <section class="report-section">
                    <h4>Summary</h4>
                    <p>${escapeHtml(report.summary || "No summary available.")}</p>
                </section>

                <section class="report-section">
                    <h4>Severity</h4>
                    <p>${escapeHtml(report.severity || "Unknown")}</p>
                </section>

                <section class="report-section">
                    <h4>Likely cause</h4>
                    <p>${escapeHtml(report.likely_cause || "Not identified")}</p>
                </section>

                <section class="report-section">
                    <h4>Evidence from logs</h4>
                    ${
                        evidence.length
                            ? `<ul>${evidence.map(item =>
                                `<li>${escapeHtml(item)}</li>`
                            ).join("")}</ul>`
                            : "<p>No evidence available.</p>"
                    }
                </section>

                <section class="report-section">
                    <h4>Suggested resolution steps</h4>
                    ${
                        steps.length
                            ? `<ol>${steps.map(item =>
                                `<li>${escapeHtml(item)}</li>`
                            ).join("")}</ol>`
                            : "<p>No resolution steps available.</p>"
                    }
                </section>

                <section class="report-section">
                    <h4>Knowledge sources</h4>
                    ${
                        sources.length
                            ? `<ul>${sources.map(item =>
                                `<li>${escapeHtml(item)}</li>`
                            ).join("")}</ul>`
                            : "<p>No sources available.</p>"
                    }
                </section>

                <p class="report-mode">
                    Analysis mode: ${escapeHtml(report.mode || "Unknown")}
                </p>

            </div>
        `;

    } catch (error) {
        container.innerHTML =
            `<p>${escapeHtml(error.message)}</p>`;
    }
}



// Prevent logs from being interpreted as HTML
function escapeHtml(value) {
    return String(value ?? "").replace(/[&<>"']/g, character => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    }[character]));
}


// Load history when page opens
loadIncidentHistory();
