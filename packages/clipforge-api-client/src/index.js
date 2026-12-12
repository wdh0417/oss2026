export class ClipForgeApiError extends Error {
  constructor(status, detail) {
    const message = typeof detail === "string" ? detail : JSON.stringify(detail);
    super(message || `ClipForge API request failed with status ${status}`);
    this.name = "ClipForgeApiError";
    this.status = status;
    this.detail = detail;
  }
}

export function createClipForgeClient({ baseUrl, fetchImpl = globalThis.fetch }) {
  const parsedBaseUrl = new URL(baseUrl);
  if (!["http:", "https:"].includes(parsedBaseUrl.protocol)) {
    throw new TypeError("baseUrl must use HTTP or HTTPS");
  }
  if (typeof fetchImpl !== "function") {
    throw new TypeError("A Fetch API implementation is required");
  }

  const apiBaseUrl = baseUrl.replace(/\/+$/, "");

  async function request(path, options = {}) {
    const response = await fetchImpl(`${apiBaseUrl}${path}`, {
      ...options,
      headers: {
        Accept: "application/json",
        ...(options.body ? { "Content-Type": "application/json" } : {}),
        ...options.headers,
      },
    });

    if (response.status === 204) {
      return undefined;
    }

    const responseText = await response.text();
    let data;
    try {
      data = responseText ? JSON.parse(responseText) : undefined;
    } catch (error) {
      if (!response.ok) {
        throw new ClipForgeApiError(response.status, responseText);
      }
      throw new Error("ClipForge API returned invalid JSON", { cause: error });
    }

    if (!response.ok) {
      throw new ClipForgeApiError(
        response.status,
        data?.detail ?? data ?? responseText,
      );
    }
    return data;
  }

  return {
    createProject(project) {
      return request("/api/projects", {
        method: "POST",
        body: JSON.stringify(project),
      });
    },
    listProjects() {
      return request("/api/projects");
    },
    getProject(projectId) {
      return request(`/api/projects/${encodeURIComponent(projectId)}`);
    },
    generateScript(projectId) {
      return request(`/api/projects/${encodeURIComponent(projectId)}/generate`, {
        method: "POST",
      });
    },
    deleteProject(projectId) {
      return request(`/api/projects/${encodeURIComponent(projectId)}`, {
        method: "DELETE",
      });
    },
  };
}
