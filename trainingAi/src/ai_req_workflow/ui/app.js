const state = {
  runId: null,
  interrupt: null,
  history: [],
};

const elements = {
  startForm: document.querySelector("#startForm"),
  startButton: document.querySelector("#startButton"),
  startError: document.querySelector("#startError"),
  apiStatus: document.querySelector("#apiStatus"),
  workflowPanel: document.querySelector("#workflowPanel"),
  runId: document.querySelector("#runId"),
  workflowStatus: document.querySelector("#workflowStatus"),
  interruptKind: document.querySelector("#interruptKind"),
  interruptDetails: document.querySelector("#interruptDetails"),
  evidenceSummary: document.querySelector("#evidenceSummary"),
  evidenceCards: document.querySelector("#evidenceCards"),
  clarificationControls: document.querySelector("#clarificationControls"),
  questionList: document.querySelector("#questionList"),
  submitAnswers: document.querySelector("#submitAnswers"),
  decisionControls: document.querySelector("#decisionControls"),
  approveButton: document.querySelector("#approveButton"),
  retryButton: document.querySelector("#retryButton"),
  rejectButton: document.querySelector("#rejectButton"),
  resumeError: document.querySelector("#resumeError"),
  completedPanel: document.querySelector("#completedPanel"),
  writtenFiles: document.querySelector("#writtenFiles"),
  appliedFiles: document.querySelector("#appliedFiles"),
  evaluationResult: document.querySelector("#evaluationResult"),
  verificationResult: document.querySelector("#verificationResult"),
  history: document.querySelector("#history"),
  providerName: document.querySelector("#providerName"),
  geminiKeyGroup: document.querySelector("#geminiKeyGroup"),
  geminiApiKey: document.querySelector("#geminiApiKey"),
};

function pretty(value) {
  return JSON.stringify(value, null, 2);
}

function addHistory(label, payload) {
  state.history.push({ label, payload });
  elements.history.innerHTML = state.history
    .slice()
    .reverse()
    .map(
      (item, index) => `
        <div class="history-item">
          <span><strong>${index + 1}. ${escapeHtml(item.label)}</strong><br>${escapeHtml(
            JSON.stringify(item.payload)
          )}</span>
        </div>
      `
    )
    .join("");
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;");
}

async function api(path, options = {}) {
  const response = await fetch(path, options);
  let payload;
  try {
    payload = await response.json();
  } catch {
    payload = { detail: "Server returned no JSON" };
  }
  if (!response.ok) {
    throw new Error(payload.detail || `HTTP ${response.status}`);
  }
  return payload;
}

async function checkHealth() {
  try {
    await api("/health");
    elements.apiStatus.textContent = "API connected";
  } catch (error) {
    elements.apiStatus.textContent = "API unavailable";
    elements.apiStatus.title = error.message;
  }
}

function renderInterrupt(payload) {
  state.interrupt = payload.interrupt;
  elements.workflowPanel.classList.remove("hidden");
  elements.completedPanel.classList.add("hidden");
  elements.runId.textContent = payload.run_id;
  elements.workflowStatus.textContent = payload.status;
  elements.interruptKind.textContent = payload.interrupt.kind;
  elements.interruptDetails.textContent = pretty(payload.interrupt);
  renderEvidence(payload.interrupt);
  elements.resumeError.textContent = "";

  const kind = payload.interrupt.kind;
  elements.clarificationControls.classList.toggle("hidden", kind !== "clarification");
  elements.decisionControls.classList.toggle("hidden", kind === "clarification");
  elements.retryButton.classList.toggle("hidden", kind !== "code_review");

  if (kind === "clarification") {
    const questions = payload.interrupt.questions || [];
    elements.questionList.innerHTML = questions
      .map(
        (question, index) => `
          <label>
            ${escapeHtml(question)}
            <textarea data-question="${escapeHtml(question)}" id="answer-${index}"></textarea>
          </label>
        `
      )
      .join("");
  }

  function collectEvidence(interrupt) {
    const evidence = [...(interrupt.evidence || [])];
    const requirement = interrupt.requirement_analysis || {};
    const codebase = interrupt.codebase_analysis || {};
    const proposal = interrupt.proposal || {};
    const review = interrupt.review || {};
    evidence.push(...(requirement.evidence || []));
    evidence.push(...(codebase.evidence || []));
    evidence.push(...(proposal.evidence || []));
    evidence.push(...(review.evidence || []));
    evidence.push(...(interrupt.reconciled?.requirement?.evidence || []));
    evidence.push(...(interrupt.reconciled?.codebase?.evidence || []));
    return evidence;
  }

  function renderEvidence(interrupt) {
    const evidence = collectEvidence(interrupt);
    elements.evidenceSummary.textContent =
      evidence.length > 0
        ? `${evidence.length} dẫn chứng được Agent trích xuất`
        : "Chưa có dẫn chứng cho bước này";
    elements.evidenceCards.innerHTML = evidence
      .map(
        (item, index) => `
          <details class="evidence-card">
            <summary>${index + 1}. ${escapeHtml(item.claim || "Evidence")}</summary>
            <p class="source">
              ${escapeHtml(item.source || "unknown")}
              · lines ${escapeHtml(item.line_start || "?")}-${escapeHtml(item.line_end || "?")}
              · ${escapeHtml(item.kind || "source")}
            </p>
            <pre>${escapeHtml(item.excerpt || "")}</pre>
          </details>
        `
      )
      .join("");
  }
}

function renderCompleted(payload) {
  elements.workflowPanel.classList.add("hidden");
  elements.completedPanel.classList.remove("hidden");
  elements.workflowStatus.textContent = payload.status;
  elements.writtenFiles.textContent = (payload.written_files || []).join(", ") || "-";
  elements.appliedFiles.textContent = (payload.applied_files || []).join(", ") || "-";
  elements.evaluationResult.textContent = payload.evaluation?.passed ? "PASS" : "NOT PASSED";
  elements.verificationResult.textContent =
    payload.review?.verification?.passed ? "COMPILE + PYTEST PASS" : "NOT VERIFIED";
}

function renderResponse(payload) {
  addHistory(payload.status === "waiting_for_user" ? payload.interrupt.kind : payload.status, payload);
  if (payload.status === "waiting_for_user") {
    renderInterrupt(payload);
  } else {
    renderCompleted(payload);
  }
}

function syncProviderKeyField() {
  const isGemini = elements.providerName.value === "gemini";
  elements.geminiKeyGroup.classList.toggle("hidden", !isGemini);
  elements.geminiApiKey.required = isGemini;
}

elements.startForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  elements.startError.textContent = "";
  elements.startButton.disabled = true;
  const form = new FormData();
  form.append("requirement", document.querySelector("#requirementFile").files[0]);
  form.append("source_link", document.querySelector("#targetRoot").value);
  form.append("provider_name", elements.providerName.value);
  if (elements.providerName.value === "gemini") {
    form.append("gemini_api_key", elements.geminiApiKey.value);
  }

  try {
    const payload = await api("/api/workflows", { method: "POST", body: form });
    state.runId = payload.run_id;
    renderResponse(payload);
  } catch (error) {
    elements.startError.textContent = error.message;
  } finally {
    elements.startButton.disabled = false;
    elements.geminiApiKey.value = "";
  }
});

elements.providerName.addEventListener("change", syncProviderKeyField);

async function resume(body) {
  elements.resumeError.textContent = "";
  elements.approveButton.disabled = true;
  elements.retryButton.disabled = true;
  elements.rejectButton.disabled = true;
  elements.submitAnswers.disabled = true;

  try {
    const payload = await api(`/api/workflows/${state.runId}/resume`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    renderResponse(payload);
  } catch (error) {
    elements.resumeError.textContent = error.message;
  } finally {
    elements.approveButton.disabled = false;
    elements.retryButton.disabled = false;
    elements.rejectButton.disabled = false;
    elements.submitAnswers.disabled = false;
  }
}

elements.approveButton.addEventListener("click", () => resume({ decision: "approve" }));
elements.retryButton.addEventListener("click", () => resume({ decision: "retry" }));
elements.rejectButton.addEventListener("click", () => resume({ decision: "reject" }));

elements.submitAnswers.addEventListener("click", () => {
  const answers = {};
  elements.questionList.querySelectorAll("textarea").forEach((textarea) => {
    answers[textarea.dataset.question] = textarea.value;
  });
  resume({ answers });
});

checkHealth();
syncProviderKeyField();
