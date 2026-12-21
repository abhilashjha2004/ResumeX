/* ResumeX Frontend Application Logic */

const ALLOWED_EXTENSIONS = [".pdf", ".docx"];
const MAX_FILE_SIZE_BYTES = 4 * 1024 * 1024;

function escapeHtml(value) {
  if (value === null || value === undefined) return "";
  return String(value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function formatDate(isoString) {
  if (!isoString) return "-";
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return "-";
  return date.toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function formatFileSize(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function getRecommendationBadge(recommendation) {
  if (recommendation === "Strong Match") {
    return '<span class="badge rounded-pill badge-match-strong px-3 py-2">Strong Match</span>';
  }
  if (recommendation === "Moderate Match") {
    return '<span class="badge rounded-pill badge-match-moderate px-3 py-2">Moderate Match</span>';
  }
  return '<span class="badge rounded-pill badge-match-low px-3 py-2">Low Match</span>';
}

function getProgressBarColor(score) {
  if (score >= 75) return "bg-success";
  if (score >= 50) return "bg-warning";
  return "bg-danger";
}

function renderSkillChips(skills, variant = "neutral", emptyText = "None") {
  if (!skills || skills.length === 0) {
    return `<span class="text-muted small">${escapeHtml(emptyText)}</span>`;
  }
  const classMap = {
    match: "skill-chip-match",
    missing: "skill-chip-missing",
    neutral: "skill-chip-neutral",
    purple: "skill-chip-purple",
  };
  const cls = classMap[variant] || "skill-chip-neutral";
  return skills
    .map((skill) => `<span class="skill-chip ${cls}">${escapeHtml(skill)}</span>`)
    .join("");
}

async function apiRequest(url, options = {}) {
  const response = await fetch(url, options);
  let data = null;
  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    data = await response.json();
  }

  if (!response.ok) {
    const detail =
      data && (data.detail || data.message)
        ? data.detail || data.message
        : `Request failed with status ${response.status}`;
    throw new Error(detail);
  }
  return data;
}

function setupMobileSidebar() {
  const toggleBtn = document.getElementById("sidebarToggleBtn");
  const sidebar = document.getElementById("sidebarNav");
  if (!toggleBtn || !sidebar) return;

  toggleBtn.addEventListener("click", () => {
    sidebar.classList.toggle("open");
  });

  document.addEventListener("click", (event) => {
    if (
      window.innerWidth < 992 &&
      sidebar.classList.contains("open") &&
      !sidebar.contains(event.target) &&
      !toggleBtn.contains(event.target)
    ) {
      sidebar.classList.remove("open");
    }
  });
}

/* ---------------- DASHBOARD PAGE ---------------- */
async function initDashboardPage() {
  const recentContainer = document.getElementById("recentActivityBody");
  const topContainer = document.getElementById("topCandidatesContainer");
  const alertBox = document.getElementById("dashboardAlert");

  try {
    const data = await apiRequest("/api/dashboard");
    const { stats, recent_activity, top_candidates } = data;

    document.getElementById("statTotalScreened").textContent = stats.total_resumes_screened;
    document.getElementById("statTotalCandidates").textContent = stats.total_candidates;
    document.getElementById("statAvgScore").textContent = `${stats.average_matching_score}%`;
    document.getElementById("statShortlisted").textContent = stats.shortlisted_candidates;

    if (recent_activity.length === 0) {
      recentContainer.innerHTML = `
        <tr>
          <td colspan="5" class="empty-state">
            <i class="bi bi-inbox fs-3 d-block mb-2"></i>
            No screening activity yet. Start your first resume screening!
          </td>
        </tr>`;
    } else {
      recentContainer.innerHTML = recent_activity
        .map(
          (item) => `
          <tr>
            <td>
              <div class="fw-semibold">${escapeHtml(item.candidate_name)}</div>
              <div class="small text-muted">${escapeHtml(item.email)}</div>
            </td>
            <td>${escapeHtml(item.job_title)}</td>
            <td>
              <div class="fw-semibold">${item.matching_score.toFixed(1)}%</div>
              <div class="progress mt-1" style="height: 6px; width: 90px;">
                <div class="progress-bar ${getProgressBarColor(item.matching_score)}" style="width: ${Math.min(100, item.matching_score)}%"></div>
              </div>
            </td>
            <td>${getRecommendationBadge(item.recommendation)}</td>
            <td class="text-end">
              <a href="/candidate.html?id=${item.id}" class="btn btn-sm btn-outline-primary">View</a>
            </td>
          </tr>`
        )
        .join("");
    }

    if (top_candidates.length === 0) {
      topContainer.innerHTML = `
        <div class="empty-state">
          <i class="bi bi-award fs-3 d-block mb-2"></i>
          Top matching candidates will appear here once resumes are screened.
        </div>`;
    } else {
      topContainer.innerHTML = top_candidates
        .map(
          (item, index) => `
          <div class="d-flex align-items-center justify-content-between py-2 ${index < top_candidates.length - 1 ? "border-bottom" : ""}">
            <div class="me-3">
              <div class="fw-semibold">${index + 1}. ${escapeHtml(item.candidate_name)}</div>
              <div class="small text-muted">${escapeHtml(item.job_title)} &middot; ${item.matching_skills.length} matched skill(s)</div>
            </div>
            <div class="text-end flex-shrink-0">
              <span class="badge bg-primary-subtle text-primary fw-semibold px-2 py-1 me-2">${item.matching_score.toFixed(1)}%</span>
              <a href="/candidate.html?id=${item.id}" class="btn btn-sm btn-link text-decoration-none p-0">Details</a>
            </div>
          </div>`
        )
        .join("");
    }
  } catch (err) {
    if (alertBox) {
      alertBox.className = "alert alert-danger";
      alertBox.textContent = `Unable to load dashboard data: ${err.message}`;
    }
  }
}

/* ---------------- SCREENING PAGE ---------------- */
function initScreeningPage() {
  const form = document.getElementById("screeningForm");
  const jobTitleInput = document.getElementById("jobTitleInput");
  const jobDescInput = document.getElementById("jobDescriptionInput");
  const savedJobsSelect = document.getElementById("savedJobsSelect");
  const fillSampleBtn = document.getElementById("fillSampleBtn");
  const dropzone = document.getElementById("uploadDropzone");
  const fileInput = document.getElementById("resumeFileInput");
  const selectedFilesList = document.getElementById("selectedFilesList");
  const submitBtn = document.getElementById("submitScreeningBtn");
  const progressWrapper = document.getElementById("screeningProgressWrapper");
  const progressBar = document.getElementById("screeningProgressBar");
  const progressText = document.getElementById("screeningProgressText");
  const errorAlert = document.getElementById("screeningErrorAlert");
  const successSection = document.getElementById("screeningResultPreview");

  let selectedFiles = [];

  function showError(msg) {
    errorAlert.textContent = msg;
    errorAlert.classList.remove("d-none");
  }

  function clearError() {
    errorAlert.textContent = "";
    errorAlert.classList.add("d-none");
  }

  function renderSelectedFiles() {
    if (selectedFiles.length === 0) {
      selectedFilesList.innerHTML =
        '<div class="text-muted small">No resumes selected yet. Accepted formats: PDF (.pdf) and DOCX (.docx).</div>';
      return;
    }

    selectedFilesList.innerHTML = selectedFiles
      .map((file, idx) => {
        const ext = file.name.slice(file.name.lastIndexOf(".")).toLowerCase();
        const isValidExt = ALLOWED_EXTENSIONS.includes(ext);
        const isValidSize = file.size > 0 && file.size <= MAX_FILE_SIZE_BYTES;
        const statusBadge =
          isValidExt && isValidSize
            ? '<span class="badge bg-success-subtle text-success">Ready</span>'
            : '<span class="badge bg-danger-subtle text-danger">Invalid file</span>';

        return `
        <div class="d-flex align-items-center justify-content-between border rounded-3 px-3 py-2 mb-2 bg-white">
          <div class="d-flex align-items-center gap-2 text-truncate me-2">
            <i class="bi bi-file-earmark-text text-primary"></i>
            <span class="fw-medium text-truncate">${escapeHtml(file.name)}</span>
            <span class="text-muted small">(${formatFileSize(file.size)})</span>
            ${statusBadge}
          </div>
          <button type="button" class="btn btn-sm btn-outline-secondary remove-file-btn" data-index="${idx}" aria-label="Remove file">
            <i class="bi bi-x-lg"></i>
          </button>
        </div>`;
      })
      .join("");

    document.querySelectorAll(".remove-file-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const index = Number(btn.dataset.index);
        selectedFiles.splice(index, 1);
        renderSelectedFiles();
      });
    });
  }

  function addFiles(fileList) {
    clearError();
    const incoming = Array.from(fileList || []);
    for (const file of incoming) {
      const exists = selectedFiles.some(
        (existing) => existing.name === file.name && existing.size === file.size
      );
      if (!exists) {
        selectedFiles.push(file);
      }
    }
    renderSelectedFiles();
  }

  // Load previously saved job descriptions for quick reuse
  apiRequest("/api/jobs")
    .then((jobs) => {
      if (!savedJobsSelect || !Array.isArray(jobs) || jobs.length === 0) return;
      jobs.forEach((job) => {
        const option = document.createElement("option");
        option.value = job.id;
        option.textContent = `${job.job_title} (${job.required_skills.length} skills detected)`;
        option.dataset.title = job.job_title;
        option.dataset.description = job.job_description;
        savedJobsSelect.appendChild(option);
      });
    })
    .catch(() => {
      // Non-blocking optional helper
    });

  if (savedJobsSelect) {
    savedJobsSelect.addEventListener("change", () => {
      const opt = savedJobsSelect.selectedOptions[0];
      if (opt && opt.value) {
        jobTitleInput.value = opt.dataset.title || "";
        jobDescInput.value = opt.dataset.description || "";
      }
    });
  }

  if (fillSampleBtn) {
    fillSampleBtn.addEventListener("click", () => {
      jobTitleInput.value = "Python Backend & ML Developer";
      jobDescInput.value =
        "We are looking for a Python Backend & ML Developer skilled in Python, FastAPI, SQL, PostgreSQL, Pandas, Scikit-learn, Machine Learning, REST API, Docker, and Git. Experience building NLP pipelines and deploying web APIs is a strong plus.";
    });
  }

  dropzone.addEventListener("click", () => fileInput.click());

  dropzone.addEventListener("dragover", (e) => {
    e.preventDefault();
    dropzone.classList.add("dragover");
  });

  dropzone.addEventListener("dragleave", () => {
    dropzone.classList.remove("dragover");
  });

  dropzone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropzone.classList.remove("dragover");
    addFiles(e.dataTransfer.files);
  });

  fileInput.addEventListener("change", () => {
    addFiles(fileInput.files);
    fileInput.value = "";
  });

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    clearError();
    successSection.classList.add("d-none");

    const title = jobTitleInput.value.trim();
    const description = jobDescInput.value.trim();

    if (title.length < 2) {
      showError("Please enter a valid Job Title (at least 2 characters).");
      return;
    }
    if (description.length < 10) {
      showError("Please enter a Job Description of at least 10 characters.");
      return;
    }
    if (selectedFiles.length === 0) {
      showError("Please upload at least one PDF or DOCX resume.");
      return;
    }

    const formData = new FormData();
    formData.append("job_title", title);
    formData.append("job_description", description);
    selectedFiles.forEach((file) => formData.append("files", file));

    submitBtn.disabled = true;
    progressWrapper.classList.remove("d-none");
    progressBar.style.width = "30%";
    progressText.textContent = `Uploading and screening ${selectedFiles.length} resume(s)...`;

    // Use XMLHttpRequest to show real upload progress
    const xhr = new XMLHttpRequest();
    xhr.open("POST", "/api/screen-resumes");

    xhr.upload.addEventListener("progress", (evt) => {
      if (evt.lengthComputable) {
        const pct = Math.min(85, Math.round((evt.loaded / evt.total) * 85));
        progressBar.style.width = `${pct}%`;
      }
    });

    xhr.addEventListener("load", () => {
      submitBtn.disabled = false;
      progressBar.style.width = "100%";

      let payload = null;
      try {
        payload = JSON.parse(xhr.responseText);
      } catch {
        payload = null;
      }

      if (xhr.status >= 200 && xhr.status < 300 && payload) {
        progressWrapper.classList.add("d-none");
        selectedFiles = [];
        renderSelectedFiles();

        const rowsHtml = payload.results
          .map(
            (r) => `
            <tr>
              <td class="fw-semibold">${escapeHtml(r.candidate_name)}</td>
              <td>${r.matching_score.toFixed(1)}%</td>
              <td>${getRecommendationBadge(r.recommendation)}</td>
              <td>${renderSkillChips(r.matching_skills, "match", "None")}</td>
              <td class="text-end">
                <a href="/candidate.html?id=${r.id}" class="btn btn-sm btn-outline-primary">View Details</a>
              </td>
            </tr>`
          )
          .join("");

        successSection.innerHTML = `
          <div class="alert alert-success d-flex flex-wrap justify-content-between align-items-center gap-2">
            <div>
              <i class="bi bi-check-circle-fill me-2"></i>
              <strong>${escapeHtml(payload.message)}</strong>
            </div>
            <a href="/results.html?job_id=${payload.job.id}" class="btn btn-sm btn-success">
              Open Full Screening Results
            </a>
          </div>
          <div class="table-responsive">
            <table class="table table-hover align-middle mb-0">
              <thead>
                <tr>
                  <th>Candidate</th>
                  <th>Matching Score</th>
                  <th>Recommendation</th>
                  <th>Matching Skills</th>
                  <th class="text-end">Details</th>
                </tr>
              </thead>
              <tbody>${rowsHtml}</tbody>
            </table>
          </div>`;
        successSection.classList.remove("d-none");
      } else {
        progressWrapper.classList.add("d-none");
        const detail =
          payload && (payload.detail || payload.message)
            ? payload.detail || payload.message
            : "Screening failed. Please verify the uploaded files and try again.";
        showError(detail);
      }
    });

    xhr.addEventListener("error", () => {
      submitBtn.disabled = false;
      progressWrapper.classList.add("d-none");
      showError("Network error while communicating with the server.");
    });

    xhr.send(formData);
  });

  renderSelectedFiles();
}

/* ---------------- RESULTS PAGE ---------------- */
async function initResultsPage() {
  const tableBody = document.getElementById("resultsTableBody");
  const jobFilter = document.getElementById("filterJobSelect");
  const recFilter = document.getElementById("filterRecSelect");
  const sortSelect = document.getElementById("sortResultsSelect");
  const searchInput = document.getElementById("searchResultsInput");
  const alertBox = document.getElementById("resultsAlert");
  const countBadge = document.getElementById("resultsCountBadge");

  const params = new URLSearchParams(window.location.search);
  const initialJobId = params.get("job_id") || "";

  // Populate Job filter dropdown
  try {
    const jobs = await apiRequest("/api/jobs");
    jobs.forEach((job) => {
      const opt = document.createElement("option");
      opt.value = String(job.id);
      opt.textContent = `${job.job_title} (#${job.id})`;
      jobFilter.appendChild(opt);
    });
    if (initialJobId) {
      jobFilter.value = initialJobId;
    }
  } catch {
    // Continue even if jobs dropdown fails
  }

  async function loadResults() {
    alertBox.classList.add("d-none");
    const query = new URLSearchParams();
    if (jobFilter.value) query.set("job_id", jobFilter.value);
    if (recFilter.value) query.set("recommendation", recFilter.value);
    if (sortSelect.value) query.set("sort_by", sortSelect.value);
    if (searchInput.value.trim()) query.set("search", searchInput.value.trim());

    try {
      const results = await apiRequest(`/api/results?${query.toString()}`);
      countBadge.textContent = `${results.length} candidate(s)`;

      if (results.length === 0) {
        tableBody.innerHTML = `
          <tr>
            <td colspan="8" class="empty-state">
              <i class="bi bi-search fs-3 d-block mb-2"></i>
              No screening results match your filters.
              <div class="mt-3">
                <a href="/screening.html" class="btn btn-sm btn-rx-primary">Screen New Resumes</a>
              </div>
            </td>
          </tr>`;
        return;
      }

      tableBody.innerHTML = results
        .map(
          (r) => `
          <tr>
            <td>
              <div class="fw-semibold">${escapeHtml(r.candidate_name)}</div>
              <div class="small text-muted">${escapeHtml(r.job_title)}</div>
            </td>
            <td>${escapeHtml(r.email)}</td>
            <td>${escapeHtml(r.phone)}</td>
            <td>
              <div class="fw-bold">${r.matching_score.toFixed(1)}%</div>
              <div class="progress mt-1" style="height: 6px; width: 85px;">
                <div class="progress-bar ${getProgressBarColor(r.matching_score)}" style="width: ${Math.min(100, r.matching_score)}%"></div>
              </div>
            </td>
            <td style="min-width: 170px;">${renderSkillChips(r.matching_skills, "match", "None")}</td>
            <td style="min-width: 170px;">${renderSkillChips(r.missing_skills, "missing", "None")}</td>
            <td>${getRecommendationBadge(r.recommendation)}</td>
            <td class="text-end text-nowrap">
              <a href="/candidate.html?id=${r.id}" class="btn btn-sm btn-outline-primary me-1">
                <i class="bi bi-eye me-1"></i>View Details
              </a>
              <button type="button" class="btn btn-sm btn-outline-danger delete-result-btn" data-id="${r.id}" data-name="${escapeHtml(r.candidate_name)}">
                <i class="bi bi-trash"></i>
              </button>
            </td>
          </tr>`
        )
        .join("");

      document.querySelectorAll(".delete-result-btn").forEach((btn) => {
        btn.addEventListener("click", async () => {
          const id = btn.dataset.id;
          const name = btn.dataset.name;
          if (!window.confirm(`Delete screening result for "${name}"?`)) return;

          try {
            await apiRequest(`/api/results/${id}`, { method: "DELETE" });
            await loadResults();
          } catch (err) {
            alertBox.className = "alert alert-danger";
            alertBox.textContent = err.message;
          }
        });
      });
    } catch (err) {
      alertBox.className = "alert alert-danger";
      alertBox.textContent = `Error loading screening results: ${err.message}`;
    }
  }

  jobFilter.addEventListener("change", loadResults);
  recFilter.addEventListener("change", loadResults);
  sortSelect.addEventListener("change", loadResults);

  let searchTimer = null;
  searchInput.addEventListener("input", () => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(loadResults, 250);
  });

  await loadResults();
}

/* ---------------- CANDIDATE DETAILS PAGE ---------------- */
async function initCandidatePage() {
  const params = new URLSearchParams(window.location.search);
  const resultId = params.get("id");
  const alertBox = document.getElementById("candidateAlert");
  const contentWrapper = document.getElementById("candidateContent");

  if (!resultId) {
    alertBox.className = "alert alert-warning";
    alertBox.innerHTML =
      'No candidate result ID specified. <a href="/results.html" class="alert-link">Return to Screening Results</a>.';
    return;
  }

  try {
    const detail = await apiRequest(`/api/results/${encodeURIComponent(resultId)}`);
    contentWrapper.classList.remove("d-none");

    document.getElementById("candName").textContent = detail.candidate_name;
    document.getElementById("candEmail").textContent = detail.email;
    document.getElementById("candPhone").textContent = detail.phone;
    document.getElementById("candFilename").textContent = detail.resume_filename;
    document.getElementById("candJobTitle").textContent = detail.job_title;
    document.getElementById("candDate").textContent = formatDate(detail.created_at);

    const score = detail.matching_score;
    document.getElementById("candScoreText").textContent = `${score.toFixed(1)}%`;

    const progressBar = document.getElementById("candScoreBar");
    progressBar.style.width = `${Math.min(100, score)}%`;
    progressBar.className = `progress-bar ${getProgressBarColor(score)}`;
    progressBar.setAttribute("aria-valuenow", String(score));

    document.getElementById("candRecommendationBadge").innerHTML = getRecommendationBadge(
      detail.recommendation
    );

    const requiredCount = detail.required_skills.length;
    const matchedCount = detail.matching_skills.length;
    const skillCoverage = requiredCount > 0 ? Math.round((matchedCount / requiredCount) * 100) : 0;
    document.getElementById("candSkillCoverageText").textContent =
      requiredCount > 0
        ? `${matchedCount} of ${requiredCount} required skills (${skillCoverage}%)`
        : "No predefined skills detected in job description";

    document.getElementById("candResumeSkills").innerHTML = renderSkillChips(
      detail.resume_skills,
      "neutral",
      "No known technical skills detected"
    );
    document.getElementById("candRequiredSkills").innerHTML = renderSkillChips(
      detail.required_skills,
      "purple",
      "No known technical skills detected in job description"
    );
    document.getElementById("candMatchingSkills").innerHTML = renderSkillChips(
      detail.matching_skills,
      "match",
      "No matching skills found"
    );
    document.getElementById("candMissingSkills").innerHTML = renderSkillChips(
      detail.missing_skills,
      "missing",
      "No missing skills"
    );

    document.getElementById("candExtractedText").textContent = detail.extracted_text;
    document.getElementById("candJobDescText").textContent = detail.job_description;

    const copyBtn = document.getElementById("copyResumeTextBtn");
    if (copyBtn) {
      copyBtn.addEventListener("click", async () => {
        try {
          await navigator.clipboard.writeText(detail.extracted_text);
          copyBtn.innerHTML = '<i class="bi bi-check2 me-1"></i>Copied';
          setTimeout(() => {
            copyBtn.innerHTML = '<i class="bi bi-clipboard me-1"></i>Copy Text';
          }, 1500);
        } catch {
          // Ignore clipboard errors in restricted browsers
        }
      });
    }

    const deleteBtn = document.getElementById("deleteCandidateResultBtn");
    if (deleteBtn) {
      deleteBtn.addEventListener("click", async () => {
        if (!window.confirm(`Delete screening result for "${detail.candidate_name}"?`)) return;
        try {
          await apiRequest(`/api/results/${detail.id}`, { method: "DELETE" });
          window.location.href = "/results.html";
        } catch (err) {
          alertBox.className = "alert alert-danger";
          alertBox.textContent = err.message;
        }
      });
    }
  } catch (err) {
    alertBox.className = "alert alert-danger";
    alertBox.innerHTML = `${escapeHtml(err.message)} <a href="/results.html" class="alert-link ms-2">Back to Results</a>`;
  }
}

document.addEventListener("DOMContentLoaded", () => {
  setupMobileSidebar();
  const page = document.body.dataset.page;
  if (page === "dashboard") initDashboardPage();
  if (page === "screening") initScreeningPage();
  if (page === "results") initResultsPage();
  if (page === "candidate") initCandidatePage();
});
