/** Single-patient symptom entry, history, and trend interactions. */

const symptomForm = document.querySelector("#symptom-form");
const symptomPanel = document.querySelector("#symptom-panel");
const historyPanel = document.querySelector("#history-panel");
const navigationLinks = document.querySelectorAll(".sidebar-link[data-view]");
const dashboard = document.querySelector(".dashboard");
const sidebarToggle = document.querySelector("#sidebar-toggle");
const symptomDescription = document.querySelector("#symptom-description");
const severityInput = document.querySelector("#severity");
const timestampInput = document.querySelector("#timestamp");
const saveButton = document.querySelector("#save-button");
const submissionMessage = document.querySelector("#submission-message");
const pageMessage = document.querySelector("#page-message");
const historyMessage = document.querySelector("#history-message");
const historyRows = document.querySelector("#history-rows");
const entryCount = document.querySelector("#entry-count");
const trendCard = document.querySelector("#trend-card");
const severityChart = document.querySelector("#severity-chart");

const svgNamespace = "http://www.w3.org/2000/svg";
let patientId = null;

/**
 * Display the selected tracker section and update its navigation state.
 * @param {"symptom"|"history"} view Section to display.
 */
function showView(view) {
  const isHistory = view === "history";
  symptomPanel.hidden = isHistory;
  historyPanel.hidden = !isHistory;

  for (const link of navigationLinks) {
    const isActive = link.dataset.view === view;
    link.classList.toggle("is-active", isActive);
    if (isActive) {
      link.setAttribute("aria-current", "page");
    } else {
      link.removeAttribute("aria-current");
    }
  }

  window.scrollTo({ top: 0, behavior: "smooth" });
}

/**
 * Expand or collapse the sidebar and keep its accessible label in sync.
 * @param {boolean} collapsed Whether the sidebar should be collapsed.
 */
function setSidebarCollapsed(collapsed) {
  dashboard.classList.toggle("sidebar-collapsed", collapsed);
  sidebarToggle.setAttribute("aria-expanded", String(!collapsed));
  sidebarToggle.setAttribute(
    "aria-label",
    collapsed ? "Expand sidebar" : "Collapse sidebar",
  );
  sidebarToggle.title = collapsed ? "Expand sidebar" : "Collapse sidebar";
}

/**
 * Display a status message using text content.
 * @param {HTMLElement} element Status element to update.
 * @param {string} message Message for the patient.
 * @param {"neutral"|"success"|"error"} state Message style.
 */
function setMessage(element, message, state = "neutral") {
  element.textContent = message;
  element.dataset.state = state;
}

/**
 * Extract a useful message from a failed API response.
 * @param {Response} response Failed HTTP response.
 * @returns {Promise<string>} A user-readable error.
 */
async function readErrorMessage(response) {
  try {
    const body = await response.json();
    if (typeof body.detail === "string") {
      return body.detail;
    }
    if (Array.isArray(body.detail)) {
      const messages = body.detail
        .map((issue) => issue.msg)
        .filter((message) => typeof message === "string");
      if (messages.length > 0) {
        return messages.join(" ");
      }
    }
  } catch {
    return `The request failed (${response.status}). Please try again.`;
  }
  return `The request failed (${response.status}). Please try again.`;
}

/**
 * Format a date for the datetime-local input in the browser's local timezone.
 * @param {Date} date Date to format.
 * @returns {string} A datetime-local input value.
 */
function toLocalDateTimeValue(date) {
  const localDate = new Date(date.getTime() - date.getTimezoneOffset() * 60_000);
  return localDate.toISOString().slice(0, 16);
}

/**
 * Format an API timestamp for the symptom history table.
 * @param {string} value Timestamp returned by the API.
 * @returns {string} A localized date and time.
 */
function formatTimestamp(value) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return "Date unavailable";
  }
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}

/**
 * Format a UTC day timestamp for chart labels.
 * @param {number} day UTC midnight timestamp.
 * @returns {string} A localized month and day.
 */
function formatChartDate(day) {
  return new Intl.DateTimeFormat(undefined, {
    month: "short",
    day: "numeric",
    timeZone: "UTC",
  }).format(new Date(day));
}

/**
 * Render severity history in ascending timestamp order.
 * @param {Array<{timestamp: string, symptom_description: string, severity: number}>} entries Symptom entries.
 */
function renderHistory(entries) {
  historyRows.replaceChildren();

  for (const entry of entries) {
    const row = document.createElement("tr");
    const dateCell = document.createElement("td");
    const descriptionCell = document.createElement("td");
    const severityCell = document.createElement("td");
    const badge = document.createElement("span");

    dateCell.textContent = formatTimestamp(entry.timestamp);
    descriptionCell.textContent = entry.symptom_description;
    badge.className = "severity-badge";
    badge.dataset.level = String(entry.severity);
    badge.textContent = `${entry.severity} / 10`;
    severityCell.append(badge);
    row.append(dateCell, descriptionCell, severityCell);
    historyRows.append(row);
  }

  entryCount.textContent = `${entries.length} ${entries.length === 1 ? "entry" : "entries"}`;

  if (entries.length === 0) {
    setMessage(historyMessage, "No symptom entries yet. Add one using the form.", "neutral");
    trendCard.hidden = true;
    return;
  }

  setMessage(historyMessage, "", "neutral");
  renderSeverityTrend(entries);
}

/**
 * Draw average daily severity for the last 30 UTC days using an SVG chart.
 * @param {Array<{timestamp: string, severity: number}>} entries Symptom entries.
 */
function renderSeverityTrend(entries) {
  severityChart.replaceChildren();
  trendCard.hidden = false;

  const chartTitle = document.createElementNS(svgNamespace, "title");
  chartTitle.textContent = "Average symptom severity by day for the last 30 days";
  severityChart.append(chartTitle);

  const chart = { left: 38, right: 548, top: 12, bottom: 166 };
  const verticalRange = chart.bottom - chart.top;
  const horizontalRange = chart.right - chart.left;
  const millisecondsPerDay = 24 * 60 * 60 * 1000;
  const today = new Date();
  const lastDay = Date.UTC(
    today.getUTCFullYear(),
    today.getUTCMonth(),
    today.getUTCDate(),
  );
  const firstDay = lastDay - 29 * millisecondsPerDay;
  const severityByDay = new Map();

  for (const entry of entries) {
    const date = new Date(entry.timestamp);
    if (Number.isNaN(date.getTime())) {
      continue;
    }

    const day = Date.UTC(date.getUTCFullYear(), date.getUTCMonth(), date.getUTCDate());
    if (day < firstDay || day > lastDay) {
      continue;
    }
    const severities = severityByDay.get(day) || [];
    severities.push(entry.severity);
    severityByDay.set(day, severities);
  }

  const dailyAverages = Array.from(severityByDay, ([day, severities]) => ({
    day,
    average: severities.reduce((total, severity) => total + severity, 0) / severities.length,
  })).sort((first, second) => first.day - second.day);

  for (const severity of [1, 5, 10]) {
    const y = chart.bottom - ((severity - 1) / 9) * verticalRange;
    const gridLine = document.createElementNS(svgNamespace, "line");
    gridLine.setAttribute("x1", String(chart.left));
    gridLine.setAttribute("x2", String(chart.right));
    gridLine.setAttribute("y1", String(y));
    gridLine.setAttribute("y2", String(y));
    gridLine.setAttribute("class", "chart-gridline");
    severityChart.append(gridLine);

    const label = document.createElementNS(svgNamespace, "text");
    label.setAttribute("x", "25");
    label.setAttribute("y", String(y + 3));
    label.setAttribute("class", "chart-axis-label");
    label.textContent = String(severity);
    severityChart.append(label);
  }

  const points = dailyAverages.map(({ day, average }) => ({
    x: chart.left + ((day - firstDay) / (lastDay - firstDay || 1)) * horizontalRange,
    y: chart.bottom - ((average - 1) / 9) * verticalRange,
    day,
    average,
  }));

  if (points.length === 0) {
    const emptyMessage = document.createElementNS(svgNamespace, "text");
    emptyMessage.setAttribute("x", String(chart.left + horizontalRange / 2));
    emptyMessage.setAttribute("y", "92");
    emptyMessage.setAttribute("text-anchor", "middle");
    emptyMessage.setAttribute("class", "chart-axis-label");
    emptyMessage.textContent = "No entries in the last 30 days";
    severityChart.append(emptyMessage);
  }

  if (points.length > 1) {
    const line = document.createElementNS(svgNamespace, "polyline");
    line.setAttribute("points", points.map((point) => `${point.x},${point.y}`).join(" "));
    line.setAttribute("class", "chart-line");
    severityChart.append(line);
  }

  for (const point of points) {
    const marker = document.createElementNS(svgNamespace, "circle");
    marker.setAttribute("cx", String(point.x));
    marker.setAttribute("cy", String(point.y));
    marker.setAttribute("r", "4");
    marker.setAttribute("class", "chart-point");
    marker.setAttribute(
      "aria-label",
      `Average severity ${point.average.toFixed(1)} on ${formatChartDate(point.day)}`,
    );
    severityChart.append(marker);
  }

  for (const [day, x, anchor] of [
    [firstDay, chart.left, "start"],
    [lastDay, chart.right, "end"],
  ]) {
    const dateLabel = document.createElementNS(svgNamespace, "text");
    dateLabel.setAttribute("x", String(x));
    dateLabel.setAttribute("y", "190");
    dateLabel.setAttribute("text-anchor", anchor);
    dateLabel.setAttribute("class", "chart-axis-label chart-date-label");
    dateLabel.textContent = formatChartDate(day);
    severityChart.append(dateLabel);
  }
}

/**
 * Fetch this patient's symptom history from the API.
 * @returns {Promise<void>} Resolves after the history has been refreshed.
 */
async function loadHistory() {
  if (!patientId) {
    return;
  }

  setMessage(historyMessage, "Loading symptom history…", "neutral");
  historyRows.replaceChildren();
  trendCard.hidden = true;

  try {
    const response = await fetch(
      `/api/patients/${encodeURIComponent(patientId)}/symptoms`,
    );
    if (!response.ok) {
      throw new Error(await readErrorMessage(response));
    }
    renderHistory(await response.json());
    setMessage(pageMessage, "", "neutral");
  } catch (error) {
    setMessage(historyMessage, error.message, "error");
    setMessage(pageMessage, "Symptom history could not be loaded.", "error");
    entryCount.textContent = "— entries";
  }
}

/**
 * Submit a symptom and refresh the history after a successful response.
 * @param {SubmitEvent} event Symptom form submission.
 * @returns {Promise<void>} Resolves when the submission completes.
 */
async function saveSymptom(event) {
  event.preventDefault();
  if (!patientId) {
    setMessage(submissionMessage, "The patient record is not available.", "error");
    return;
  }

  const date = new Date(timestampInput.value);
  if (Number.isNaN(date.getTime())) {
    setMessage(submissionMessage, "Choose a valid date and time.", "error");
    return;
  }

  saveButton.disabled = true;
  saveButton.querySelector("span").textContent = "Saving…";
  setMessage(submissionMessage, "", "neutral");

  try {
    const response = await fetch("/api/symptoms", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        patient_id: patientId,
        symptom_description: symptomDescription.value.trim(),
        severity: Number(severityInput.value),
        timestamp: date.toISOString(),
      }),
    });
    if (!response.ok) {
      throw new Error(await readErrorMessage(response));
    }

    const result = await response.json();
    setMessage(submissionMessage, result.message, "success");
    symptomForm.reset();
    timestampInput.value = toLocalDateTimeValue(new Date());
    await loadHistory();
    showView("history");
    if (pageMessage.dataset.state !== "error") {
      setMessage(pageMessage, result.message, "success");
    }
  } catch (error) {
    setMessage(submissionMessage, error.message, "error");
  } finally {
    saveButton.disabled = false;
    saveButton.querySelector("span").textContent = "Save symptom";
  }
}

/**
 * Load the configured patient ID and the existing symptom history.
 * @returns {Promise<void>} Resolves after the initial requests complete.
 */
async function initializeTracker() {
  document.querySelector("#today-date").textContent = new Intl.DateTimeFormat(undefined, {
    dateStyle: "full",
  }).format(new Date());
  timestampInput.value = toLocalDateTimeValue(new Date());
  saveButton.disabled = true;

  try {
    const response = await fetch("/api/patient");
    if (!response.ok) {
      throw new Error(await readErrorMessage(response));
    }
    const patient = await response.json();
    patientId = patient.patient_id;
    saveButton.disabled = false;
    await loadHistory();
  } catch (error) {
    saveButton.disabled = true;
    setMessage(
      pageMessage,
      `The tracker could not connect to its configuration. ${error.message}`,
      "error",
    );
    setMessage(historyMessage, "Reload the app after checking its configuration.", "error");
  }
}

symptomForm.addEventListener("submit", saveSymptom);
sidebarToggle.addEventListener("click", () => {
  setSidebarCollapsed(!dashboard.classList.contains("sidebar-collapsed"));
});
for (const link of navigationLinks) {
  link.addEventListener("click", (event) => {
    event.preventDefault();
    showView(link.dataset.view);
  });
}
showView("symptom");
initializeTracker();
