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

function setConnectionStatus(message, state) {
  connectionStatus.textContent = message;
  connectionStatus.dataset.state = state;
}

async function requestApi(path, options = {}) {
  if (!apiBaseUrl) {
    throw new Error("프런트엔드 빌드에 백엔드 API 주소가 설정되지 않았습니다.");
  }

  const response = await fetch(`${apiBaseUrl}${path}`, options);
  const body = response.status === 204 ? null : await response.json();
  if (!response.ok) {
    const detail = body && body.detail;
    throw new Error(typeof detail === "string" ? detail : `요청 실패 (${response.status})`);
  }
  return body;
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

  if (!script) {
    addResultBlock(scriptContent, "상태", "이 프로젝트에는 아직 스크립트가 없습니다.");
    resultPanel.hidden = false;
    return;
  }

  addResultBlock(scriptContent, "첫 문장 · Hook", script.hook);
  addResultBlock(scriptContent, "핵심 메시지", script.core_message);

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
  scriptContent.append(sceneBlock);

  addResultBlock(scriptContent, "마무리 · CTA", script.cta);
  addResultBlock(scriptContent, "게시 제목", script.title);
  addResultBlock(scriptContent, "게시 설명", script.description);
  addResultBlock(scriptContent, "해시태그", script.hashtags.join(" "), "result-text hashtags");
  resultPanel.hidden = false;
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
  const projects = await requestApi("/api/projects");
  renderProjects(projects);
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
    await refreshProjects();
  } catch (error) {
    formMessage.textContent = error.message;
  } finally {
    generateButton.disabled = false;
    generateButton.querySelector("span").textContent = "스크립트 만들기";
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
    setConnectionStatus("백엔드 연결됨", "connected");
    await refreshProjects();
  } catch (error) {
    setConnectionStatus("백엔드 연결 실패", "error");
    formMessage.textContent = error.message;
    generateButton.disabled = true;
  }
}

initialize();
