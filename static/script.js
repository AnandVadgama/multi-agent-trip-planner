let currentThreadId = localStorage.getItem("travel_thread_id") || null;
let latestAnswerMarkdown = "";
let waitingForApproval = false;

const AGENT_LABELS = {
  flight_agent: "Flight Specialist",
  hotel_agent: "Hotel Specialist",
  weather_agent: "Weather Specialist",
  budget_agent: "Budget Analyst",
  itinerary_agent: "Itinerary Planner"
};

function setPrompt(text) {
  const input = document.getElementById("userInput");
  input.value = text;
  input.focus();
}

function resetSession() {
  currentThreadId = null;
  latestAnswerMarkdown = "";
  waitingForApproval = false;
  localStorage.removeItem("travel_thread_id");

  document.getElementById("userInput").value = "";
  document.getElementById("approvalFeedback").value = "";
  document.getElementById("workflowSection").classList.add("hidden");
  document.getElementById("approvalSection").classList.add("hidden");
  document.getElementById("resultSection").classList.add("hidden");
  hideError();
  document.getElementById("userInput").focus();
}

function setLoading(isLoading, mode = "draft") {
  const sendBtn = document.getElementById("sendBtn");
  const btnText = document.getElementById("btnText");
  const btnLoader = document.getElementById("btnLoader");
  const approveBtn = document.getElementById("approveBtn");
  const reviseBtn = document.getElementById("reviseBtn");
  const loadingBanner = document.getElementById("loadingBanner");
  const loadingText = document.getElementById("loadingText");

  sendBtn.disabled = isLoading;
  approveBtn.disabled = isLoading;
  reviseBtn.disabled = isLoading;

  if (isLoading) {
    loadingText.textContent =
      mode === "approval"
        ? "Applying your review and finalizing the travel plan…"
        : "Coordinating specialist agents and gathering live travel data…";
    loadingBanner.classList.remove("hidden");
  } else {
    loadingBanner.classList.add("hidden");
  }

  if (isLoading && mode === "draft") {
    btnText.classList.add("hidden");
    btnLoader.classList.remove("hidden");
  } else {
    btnText.classList.remove("hidden");
    btnLoader.classList.add("hidden");
  }
}

function showError(message) {
  const errorBox = document.getElementById("errorBox");
  errorBox.textContent = message;
  errorBox.classList.remove("hidden");
}

function hideError() {
  const errorBox = document.getElementById("errorBox");
  errorBox.classList.add("hidden");
  errorBox.textContent = "";
}

function renderMarkdown(element, markdown) {
  if (typeof marked !== "undefined") {
    element.innerHTML = marked.parse(markdown || "");
  } else {
    element.innerText = markdown || "";
  }
}

function showWorkflow(data) {
  const section = document.getElementById("workflowSection");
  const reasoning = document.getElementById("supervisorReasoning");
  const chips = document.getElementById("agentChips");
  const guardrailBadge = document.getElementById("guardrailBadge");

  reasoning.textContent = data.supervisor_reasoning || "Routing completed.";
  chips.innerHTML = "";

  (data.selected_agents || []).forEach((agent) => {
    const chip = document.createElement("span");
    chip.className = "agent-chip";
    chip.textContent = AGENT_LABELS[agent] || agent;
    chips.appendChild(chip);
  });

  if (data.guardrail_allowed === false) {
    guardrailBadge.textContent = "Guardrail blocked";
    guardrailBadge.classList.add("blocked");
  } else {
    guardrailBadge.textContent = "Guardrail passed";
    guardrailBadge.classList.remove("blocked");
  }

  section.classList.remove("hidden");
}

function showResult(answer, threadId, isDraft = false) {
  latestAnswerMarkdown = answer || "";

  const resultSection = document.getElementById("resultSection");
  const resultBox = document.getElementById("resultBox");
  const threadInfo = document.getElementById("threadInfo");
  const resultTitle = document.getElementById("resultTitle");
  const resultEyebrow = document.getElementById("resultEyebrow");

  renderMarkdown(resultBox, latestAnswerMarkdown);
  threadInfo.textContent = `Thread: ${threadId}`;
  resultEyebrow.textContent = isDraft ? "Draft Review" : "Finalized";
  resultTitle.textContent = isDraft ? "Draft Travel Plan" : "Your Travel Plan";
  resultSection.classList.remove("hidden");

  resultSection.scrollIntoView({ behavior: "smooth", block: "start" });
}

function showApproval(data) {
  waitingForApproval = true;
  const section = document.getElementById("approvalSection");
  const approvalRequest = document.getElementById("approvalRequest");
  approvalRequest.textContent =
    data.approval_request ||
    "Approve this draft to generate the polished final plan, or request revisions below.";
  section.classList.remove("hidden");
}

function hideApproval() {
  waitingForApproval = false;
  document.getElementById("approvalSection").classList.add("hidden");
  document.getElementById("approvalFeedback").value = "";
}

async function sendMessage() {
  hideError();

  if (waitingForApproval) {
    showError("Approve or revise the current draft, or click New Trip to start over.");
    return;
  }

  const input = document.getElementById("userInput");
  const message = input.value.trim();

  if (!message) {
    showError("Enter a travel request first.");
    return;
  }

  setLoading(true, "draft");

  try {
    const response = await fetch("/api/travel", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        message: message,
        thread_id: currentThreadId
      })
    });

    const data = await response.json();

    if (!response.ok || !data.success) {
      throw new Error(data.error || "Something went wrong.");
    }

    currentThreadId = data.thread_id;
    localStorage.setItem("travel_thread_id", currentThreadId);

    showWorkflow(data);

    if (data.requires_approval) {
      showResult(data.itinerary || data.answer, data.thread_id, true);
      showApproval(data);
    } else {
      hideApproval();
      showResult(data.answer, data.thread_id, false);
    }
  } catch (error) {
    showError(error.message);
  } finally {
    setLoading(false, "draft");
  }
}

async function submitApproval(approved) {
  hideError();

  if (!currentThreadId || !waitingForApproval) {
    showError("No draft is waiting for approval.");
    return;
  }

  const feedbackInput = document.getElementById("approvalFeedback");
  const feedback = feedbackInput.value.trim();

  if (!approved && !feedback) {
    showError("Enter revision feedback before requesting changes.");
    feedbackInput.focus();
    return;
  }

  setLoading(true, "approval");

  try {
    const response = await fetch("/api/travel/approve", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        thread_id: currentThreadId,
        approved: approved,
        feedback: feedback
      })
    });

    const data = await response.json();

    if (!response.ok || !data.success) {
      throw new Error(data.error || "Could not resume the travel workflow.");
    }

    showWorkflow(data);
    hideApproval();
    showResult(data.answer, data.thread_id, false);
  } catch (error) {
    showError(error.message);
  } finally {
    setLoading(false, "approval");
  }
}

function copyResult() {
  const text = document.getElementById("resultBox").innerText;
  if (!text) return;

  navigator.clipboard
    .writeText(text)
    .then(() => {
      const btn = document.querySelector("button[onclick='copyResult()']");
      const old = btn.textContent;
      btn.textContent = "Copied";
      setTimeout(() => {
        btn.textContent = old;
      }, 1200);
    })
    .catch(() => showError("Could not copy result."));
}

function downloadPDF() {
  const pdfContent = document.getElementById("pdfContent");
  if (!latestAnswerMarkdown || !pdfContent) {
    showError("No travel plan available to download.");
    return;
  }

  const btn = document.querySelector("button[onclick='downloadPDF()']");
  const old = btn.textContent;
  btn.textContent = "Exporting...";
  btn.disabled = true;

  html2pdf()
    .set({
      margin: 0.5,
      filename: "yatra-saathi-plan.pdf",
      image: { type: "jpeg", quality: 0.98 },
      html2canvas: { scale: 2, useCORS: true, backgroundColor: "#ffffff" },
      jsPDF: { unit: "in", format: "a4", orientation: "portrait" }
    })
    .from(pdfContent)
    .save()
    .then(() => {
      btn.textContent = old;
      btn.disabled = false;
    })
    .catch(() => {
      btn.textContent = old;
      btn.disabled = false;
      showError("Could not download PDF.");
    });
}

function handleSubmitShortcut(event) {
  const isModifier = event.metaKey || event.ctrlKey;
  const isEnter =
    event.key === "Enter" || event.code === "Enter" || event.keyCode === 13;

  if (!isModifier || !isEnter) {
    return;
  }

  event.preventDefault();
  event.stopPropagation();

  if (waitingForApproval && document.activeElement?.id === "approvalFeedback") {
    submitApproval(true);
  } else {
    sendMessage();
  }
}

window.addEventListener("keydown", handleSubmitShortcut, true);
