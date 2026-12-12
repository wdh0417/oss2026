import assert from "node:assert/strict";
import test from "node:test";

import {
  ClipForgeApiError,
  createClipForgeClient,
} from "../src/index.js";

test("creates projects using the configured API URL", async () => {
  let requestUrl;
  let requestOptions;
  const client = createClipForgeClient({
    baseUrl: "http://localhost:8000/",
    fetchImpl: async (url, options) => {
      requestUrl = url;
      requestOptions = options;
      return new Response(JSON.stringify({ id: "project-1" }), {
        status: 201,
        headers: { "Content-Type": "application/json" },
      });
    },
  });

  const project = await client.createProject({
    topic: "Coffee",
    target: "Beginners",
    tone: "explanatory",
  });

  assert.equal(requestUrl, "http://localhost:8000/api/projects");
  assert.equal(requestOptions.method, "POST");
  assert.equal(requestOptions.headers["Content-Type"], "application/json");
  assert.deepEqual(JSON.parse(requestOptions.body), {
    topic: "Coffee",
    target: "Beginners",
    tone: "explanatory",
  });
  assert.deepEqual(project, { id: "project-1" });
});

test("encodes project IDs and returns no content for delete", async () => {
  const requestUrls = [];
  const client = createClipForgeClient({
    baseUrl: "http://localhost:8000",
    fetchImpl: async (url) => {
      requestUrls.push(url);
      return new Response(null, { status: 204 });
    },
  });

  await client.generateScript("project/1");
  const result = await client.deleteProject("project/1");

  assert.equal(
    requestUrls[0],
    "http://localhost:8000/api/projects/project%2F1/generate",
  );
  assert.equal(result, undefined);
});

test("surfaces API errors with their status and detail", async () => {
  const client = createClipForgeClient({
    baseUrl: "http://localhost:8000",
    fetchImpl: async () =>
      new Response(JSON.stringify({ detail: "Project not found" }), {
        status: 404,
        headers: { "Content-Type": "application/json" },
      }),
  });

  await assert.rejects(client.getProject("missing"), (error) => {
    assert.ok(error instanceof ClipForgeApiError);
    assert.equal(error.status, 404);
    assert.equal(error.message, "Project not found");
    return true;
  });
});
