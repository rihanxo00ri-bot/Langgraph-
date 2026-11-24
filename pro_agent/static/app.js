const dropZone = document.getElementById("dropZone");
const fileInput = document.getElementById("fileInput");
const selectedFileName = document.getElementById("selectedFileName");
const analyzeBtn = document.getElementById("analyzeBtn");

const uploadSection = document.getElementById("uploadSection");
const loaderSection = document.getElementById("loaderSection");
const resultsSection = document.getElementById("resultsSection");
const resetBtn = document.getElementById("resetBtn");

let currentFile = null;
let stepInterval = null;

// Drag & Drop Events
dropZone.addEventListener("click", () => fileInput.click());

dropZone.addEventListener("dragover", (e) => {
  e.preventDefault();
  dropZone.classList.add("dragover");
});

dropZone.addEventListener("dragleave", () => {
  dropZone.classList.remove("dragover");
});

dropZone.addEventListener("drop", (e) => {
  e.preventDefault();
  dropZone.classList.remove("dragover");
  if (e.dataTransfer.files.length) {
    handleFileSelect(e.dataTransfer.files[0]);
  }
});

fileInput.addEventListener("change", (e) => {
  if (e.target.files.length) {
    handleFileSelect(e.target.files[0]);
  }
});

function handleFileSelect(file) {
  if (!file.name.endsWith(".csv") && !file.name.endsWith(".xlsx")) {
    alert("Please select a valid .csv or .xlsx dataset.");
    return;
  }
  currentFile = file;
  selectedFileName.textContent = `${file.name} (${(file.size / 1024).toFixed(1)} KB)`;
  selectedFileName.classList.remove("hidden");
  analyzeBtn.disabled = false;
}

// Animated Pipeline Loader Progress
function startPipelineAnimation() {
  const stepIds = ["step-profile", "step-outliers", "step-charts", "step-llm"];
  let idx = 0;

  stepIds.forEach((id, i) => {
    const el = document.getElementById(id);
    el.classList.remove("active", "done");
    if (i === 0) el.classList.add("active");
  });

  stepInterval = setInterval(() => {
    if (idx < stepIds.length - 1) {
      document.getElementById(stepIds[idx]).classList.remove("active");
      document.getElementById(stepIds[idx]).classList.add("done");
      idx++;
      document.getElementById(stepIds[idx]).classList.add("active");
    }
  }, 1800);
}

function stopPipelineAnimation() {
  clearInterval(stepInterval);
  ["step-profile", "step-outliers", "step-charts", "step-llm"].forEach((id) => {
    const el = document.getElementById(id);
    el.classList.remove("active");
    el.classList.add("done");
  });
}

// Submit Dataset to FastAPI /analyze
analyzeBtn.addEventListener("click", async () => {
  if (!currentFile) return;

  uploadSection.classList.add("hidden");
  loaderSection.classList.remove("hidden");
  loaderSection.classList.add("fade-up");
  startPipelineAnimation();

  const formData = new FormData();
  formData.append("file", currentFile);

  try {
    const response = await fetch("/analyze", {
      method: "POST",
      body: formData,
    });

    if (!response.ok) {
      const err = await response.json();
      throw new Error(err.detail || "Analysis failed.");
    }

    const data = await response.json();
    stopPipelineAnimation();

    setTimeout(() => {
      loaderSection.classList.add("hidden");
      renderDashboard(data);
    }, 450);
  } catch (error) {
    stopPipelineAnimation();
    loaderSection.classList.add("hidden");
    uploadSection.classList.remove("hidden");
    alert(`Error: ${error.message}`);
  }
});

// Render Results Dashboard
function renderDashboard(data) {
  const { filename, metrics, visualizations, insights } = data;

  document.getElementById("resultFilename").textContent = filename;
  document.getElementById("kpiRows").textContent = metrics.rows.toLocaleString();
  document.getElementById("kpiCols").textContent = metrics.columns.length;
  document.getElementById("kpiMissing").textContent = Object.keys(metrics.missing_values || {}).length;
  document.getElementById("kpiOutliers").textContent = metrics.outliers?.isolation_forest_multivariate_count ?? 0;

  // Insights
  document.getElementById("executiveSummary").textContent = insights.executive_summary || "";
  populateList("missingInsights", insights.missing_data_recommendations);
  populateList("outlierInsights", insights.outlier_findings);
  populateList("patternInsights", insights.key_patterns_and_next_steps);

  // Missing Values Table
  const missingEntries = Object.entries(metrics.missing_values || {});
  const missingContainer = document.getElementById("missingTableContainer");
  if (missingEntries.length === 0) {
    missingContainer.innerHTML = `<p style="color:#0d7a4d;font-weight:600;">No missing values detected across any column.</p>`;
  } else {
    missingContainer.innerHTML = `
      <table>
        <thead><tr><th>Column</th><th>Missing Count</th><th>Missing %</th></tr></thead>
        <tbody>
          ${missingEntries.map(([col, info]) => `
            <tr><td><strong>${col}</strong></td><td>${info.count}</td><td>${info.pct}%</td></tr>
          `).join("")}
        </tbody>
      </table>`;
  }

  // Outliers Table
  const iqrEntries = Object.entries(metrics.outliers?.iqr_univariate || {});
  const outlierContainer = document.getElementById("outlierTableContainer");
  if (iqrEntries.length === 0) {
    outlierContainer.innerHTML = `<p style="color:#0d7a4d;font-weight:600;">No univariate IQR outliers detected.</p>`;
  } else {
    outlierContainer.innerHTML = `
      <table>
        <thead><tr><th>Column</th><th>Outlier Count</th><th>Normal Range (IQR)</th></tr></thead>
        <tbody>
          ${iqrEntries.map(([col, info]) => `
            <tr><td><strong>${col}</strong></td><td>${info.count}</td><td>[${info.bounds[0]}, ${info.bounds[1]}]</td></tr>
          `).join("")}
        </tbody>
      </table>`;
  }

  // Charts Gallery
  const gallery = document.getElementById("chartsGallery");
  gallery.innerHTML = (visualizations || []).map((url) => `
    <div class="chart-card">
      <img src="${url}" alt="Generated EDA Chart" loading="lazy" />
    </div>
  `).join("");

  resultsSection.classList.remove("hidden");
  resultsSection.classList.add("fade-up");
}

function populateList(elementId, items = []) {
  const ul = document.getElementById(elementId);
  ul.innerHTML = (items || []).map((item) => `<li>${item}</li>`).join("");
}

resetBtn.addEventListener("click", () => {
  currentFile = null;
  fileInput.value = "";
  selectedFileName.classList.add("hidden");
  analyzeBtn.disabled = true;
  resultsSection.classList.add("hidden");
  uploadSection.classList.remove("hidden");
});