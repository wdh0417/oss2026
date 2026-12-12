const apiBaseUrl = (window.CLIPFORGE_API_BASE_URL || "").replace(/\/+$/, "");
const connectionStatus = document.querySelector("#connection-status");
const projectForm = document.querySelector("#project-form");
const generateButton = document.querySelector("#generate-button");
const formMessage = document.querySelector("#form-message");
const resultPanel = document.querySelector("#result-panel");
const resultTopic = document.querySelector("#result-topic");
const scriptContent = document.querySelector("#script-content");
const projectList = document.querySelector("#project-list");
const projectCount = document.querySelector("#project-count");
const recentSection = document.querySelector("#recent-section");
const professionalToneOption = document.querySelector("#professional-tone-option");
const copyButton = document.querySelector("#copy-script");
const copyMessage = document.querySelector("#copy-message");
const analyticsStatus = document.querySelector("#analytics-status");
const experimentStatus = document.querySelector("#experiment-status");
const anonymousUserIdElement = document.querySelector("#anonymous-user-id");

const experimentName = "script_result_layout";
let anonymousUserId = null;
let featureFlags = {};
let experimentVariant = null;
let currentScript = null;

function setConnectionStatus(message, state) {
  connectionStatus.textContent = message;
  connectionStatus.dataset.state = state;
}

async function requestApi(path, options = {}) {
  if (!apiBaseUrl) {
    throw new Error("프런트엔드 빌드에 백엔드 API 주소가 설정되지 않았습니다.");
  }

  const headers = new Headers(options.headers || {});
  if (anonymousUserId) {
    headers.set("X-ClipForge-User-ID", anonymousUserId);
  }
  const response = await fetch(`${apiBaseUrl}${path}`, { ...options, headers });
  const body = response.status === 204 ? null : await response.json();
  if (!response.ok) {
    const detail = body && body.detail;
    throw new Error(typeof detail === "string" ? detail : `요청 실패 (${response.status})`);
  }
  return body;
}

function getOrCreateAnonymousUserId() {
  const storageKey = "clipforge_anonymous_user_id";
  const storedUserId = localStorage.getItem(storageKey);
  const uuidPattern =
    /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
  if (storedUserId && uuidPattern.test(storedUserId)) {
    return storedUserId.toLowerCase();
  }
  if (!window.crypto || typeof window.crypto.randomUUID !== "function") {
    throw new Error("이 브라우저는 안정적인 실험 사용자 ID 생성을 지원하지 않습니다.");
  }

  const userId = window.crypto.randomUUID();
  localStorage.setItem(storageKey, userId);
  return userId;
}

function makeElement(tag, className, text) {
  const element = document.createElement(tag);
  if (className) {
    element.className = className;
  }
  if (text !== undefined) {
    element.textContent = text;
  }
  return element;
}

function addResultBlock(parent, label, content, className = "result-text") {
  const block = makeElement("section", "result-block");
  block.append(makeElement("p", "result-label", label));
  block.append(makeElement("p", className, content));
  parent.append(block);
}

function renderScript(project) {
  const script = project.script;
  resultTopic.textContent = project.topic;
  scriptContent.replaceChildren();
  currentScript = script;
  copyButton.hidden = !featureFlags.script_copy || !script;
  copyMessage.textContent = "";

  if (!script) {
    addResultBlock(scriptContent, "상태", "이 프로젝트에는 아직 스크립트가 없습니다.");
    resultPanel.hidden = false;
    return;
  }

  const hookBlock = makeResultBlock("첫 문장 · Hook", script.hook);
  const coreMessageBlock = makeResultBlock("핵심 메시지", script.core_message);

  const sceneBlock = makeElement("section", "result-block");
  sceneBlock.append(makeElement("p", "result-label", "장면 구성"));
  const scenes = makeElement("ol", "scene-list");
  for (const scene of script.scenes) {
    const item = makeElement("li", "scene-item");
    item.append(makeElement("p", "scene-time", scene.seconds));
    item.append(makeElement("p", "scene-caption", scene.caption));
    item.append(makeElement("p", "scene-visual", scene.visual));
    scenes.append(item);
  }
  sceneBlock.append(scenes);
  scriptContent.append(hookBlock);
  if (experimentVariant === "scene_first") {
    scriptContent.append(sceneBlock, coreMessageBlock);
  } else {
    scriptContent.append(coreMessageBlock, sceneBlock);
  }

  addResultBlock(scriptContent, "마무리 · CTA", script.cta);
  addResultBlock(scriptContent, "게시 제목", script.title);
  addResultBlock(scriptContent, "게시 설명", script.description);
  addResultBlock(scriptContent, "해시태그", script.hashtags.join(" "), "result-text hashtags");
  resultPanel.hidden = false;
}

function makeResultBlock(label, content) {
  const block = makeElement("section", "result-block");
  block.append(makeElement("p", "result-label", label));
  block.append(makeElement("p", "result-text", content));
  return block;
}

function renderProjects(projects) {
  projectCount.textContent = `${projects.length}개`;
  projectList.replaceChildren();
  if (!projects.length) {
    projectList.append(
      makeElement("p", "empty-state", "아직 프로젝트가 없습니다. 첫 스크립트를 만들어 보세요."),
    );
    return;
  }

  for (const project of projects) {
    const button = makeElement("button", "project-card");
    button.type = "button";
    button.append(makeElement("span", "project-card-title", project.topic));
    button.append(
      makeElement(
        "span",
        "project-card-meta",
        `${project.target} · ${project.script ? "스크립트 있음" : "초안 없음"}`,
      ),
    );
    button.addEventListener("click", () => renderScript(project));
    projectList.append(button);
  }
}

async function refreshProjects() {
  if (!featureFlags.project_history) {
    return;
  }
  const projects = await requestApi("/api/projects");
  renderProjects(projects);
}

function applyClientConfig(config) {
  featureFlags = config.feature_flags;
  experimentVariant = config.experiments[experimentName];
  document.body.dataset.scriptLayout = experimentVariant;
  recentSection.hidden = !featureFlags.project_history;
  copyButton.hidden = !featureFlags.script_copy;
  professionalToneOption.hidden = !featureFlags.professional_tone;
  if (!featureFlags.professional_tone && projectForm.elements.tone.value === "professional") {
    projectForm.elements.tone.value = "explanatory";
  }
  experimentStatus.textContent = `실험 ${experimentVariant === "classic" ? "A" : "B"}`;
}

async function trackExperimentEvent(eventType) {
  try {
    await requestApi("/api/analytics/events", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        event_id: window.crypto.randomUUID(),
        experiment_name: experimentName,
        variant: experimentVariant,
        event_type: eventType,
      }),
    });
    analyticsStatus.textContent = "";
    return true;
  } catch (error) {
    analyticsStatus.textContent = `실험 이벤트 기록 실패: ${error.message}`;
    return false;
  }
}

async function trackExperimentExposure() {
  const storageKey = `clipforge_exposure_${experimentName}_${experimentVariant}`;
  if (localStorage.getItem(storageKey)) {
    return;
  }
  if (await trackExperimentEvent("exposure")) {
    localStorage.setItem(storageKey, "recorded");
  }
}

projectForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  formMessage.textContent = "";
  generateButton.disabled = true;
  generateButton.querySelector("span").textContent = "스크립트 작성 중...";

  try {
    const values = new FormData(projectForm);
    const project = await requestApi("/api/projects", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        topic: values.get("topic"),
        target: values.get("target"),
        tone: values.get("tone"),
      }),
    });
    const generated = await requestApi(`/api/projects/${encodeURIComponent(project.id)}/generate`, {
      method: "POST",
    });
    renderScript(generated);
    await trackExperimentEvent("conversion");
    await refreshProjects();
  } catch (error) {
    formMessage.textContent = error.message;
  } finally {
    generateButton.disabled = false;
    generateButton.querySelector("span").textContent = "스크립트 만들기";
  }
});

copyButton.addEventListener("click", async () => {
  if (!currentScript) {
    return;
  }
  const text = [
    currentScript.hook,
    currentScript.core_message,
    ...currentScript.scenes.map(
      (scene) => `${scene.seconds}\n${scene.caption}\n${scene.visual}`,
    ),
    currentScript.cta,
    currentScript.title,
    currentScript.description,
    currentScript.hashtags.join(" "),
  ].join("\n\n");

  try {
    await navigator.clipboard.writeText(text);
    copyMessage.textContent = "스크립트를 복사했습니다.";
  } catch (error) {
    copyMessage.textContent = `복사 실패: ${error.message}`;
  }
});

async function initialize() {
  if (!apiBaseUrl) {
    setConnectionStatus("API 주소가 설정되지 않았습니다", "error");
    formMessage.textContent =
      "프런트엔드를 API 주소와 함께 빌드한 뒤 새로고침해 주세요.";
    generateButton.disabled = true;
    return;
  }

  try {
    await requestApi("/health");
    anonymousUserId = getOrCreateAnonymousUserId();
    anonymousUserIdElement.textContent = anonymousUserId;
    const config = await requestApi("/api/client-config");
    applyClientConfig(config);
    setConnectionStatus("백엔드 연결됨", "connected");
    await refreshProjects();
    await trackExperimentExposure();
  } catch (error) {
    setConnectionStatus("백엔드 연결 실패", "error");
    formMessage.textContent = error.message;
    generateButton.disabled = true;
  }
}

initialize();
