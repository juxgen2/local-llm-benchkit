// Dataset catalogue: import with preview, and draft editors.
// Follows the pattern of servers.js (plain fetch against /api).
function showResult(id, message) {
  const element = document.getElementById(id);
  if (element) element.textContent = message;
}

async function api(method, url, options = {}) {
  const response = await fetch(url, { method, ...options });
  let body = null;
  try { body = await response.json(); } catch { /* empty body */ }
  if (!response.ok) {
    const detail = body?.error?.message || response.statusText;
    throw new Error(detail);
  }
  return body;
}

function formDataFrom(form) {
  const data = new FormData(form);
  const file = data.get("file");
  if (!(file instanceof File) || file.size === 0) return null;
  const out = new FormData();
  out.append("file", file);
  for (const [key, value] of data.entries()) {
    if (key !== "file" && typeof value === "string" && value !== "") out.append(key, value);
  }
  return out;
}

document.addEventListener("DOMContentLoaded", () => {
  const importForm = document.getElementById("import-form");
  if (importForm) {
    const submit = document.getElementById("import-submit");
    document.getElementById("import-preview").addEventListener("click", async () => {
      const data = formDataFrom(importForm);
      if (!data) { showResult("import-result", "Choose a file first."); return; }
      try {
        const result = await api("POST", "/api/packages/validate", { body: data });
        if (result.valid) {
          showResult("import-result", `Valid: ${result.summary.case_count} cases, hash ${result.summary.content_hash}.`);
          submit.disabled = false;
        } else {
          showResult("import-result", "Invalid: " + result.errors.map((e) => `${e.path}: ${e.message}`).join("; "));
          submit.disabled = true;
        }
      } catch (error) { showResult("import-result", error.message); submit.disabled = true; }
    });
    importForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      const data = formDataFrom(importForm);
      if (!data) return;
      try {
        await api("POST", "/api/packages/import", { body: data });
        showResult("import-result", "Imported. Reloading…");
        setTimeout(() => window.location.reload(), 400);
      } catch (error) { showResult("import-result", error.message); }
    });
  }

  const datasetEditor = document.getElementById("dataset-editor");
  if (datasetEditor) {
    const id = datasetEditor.dataset.datasetId;
    datasetEditor.addEventListener("submit", async (event) => {
      event.preventDefault();
      try {
        await api("PATCH", `/api/datasets/${id}`, {
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            slug: datasetEditor.elements.slug.value,
            description: datasetEditor.elements.description.value,
            cases: JSON.parse(datasetEditor.elements.cases.value),
          }),
        });
        showResult("editor-result", "Draft saved.");
      } catch (error) { showResult("editor-result", error.message); }
    });
    datasetEditor.querySelector("[data-publish]").addEventListener("click", async () => {
      try {
        const version = await api("POST", `/api/datasets/${id}/versions`, { body: "{}" });
        showResult("editor-result", `Published version ${version.version}.`);
        window.location.reload();
      } catch (error) { showResult("editor-result", error.message); }
    });
  }

  const benchmarkEditor = document.getElementById("benchmark-editor");
  if (benchmarkEditor) {
    const id = benchmarkEditor.dataset.benchmarkId;
    benchmarkEditor.addEventListener("submit", async (event) => {
      event.preventDefault();
      const schemaRaw = benchmarkEditor.elements.output_schema.value.trim();
      try {
        await api("PATCH", `/api/benchmarks/${id}`, {
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            slug: benchmarkEditor.elements.slug.value,
            system_prompt: benchmarkEditor.elements.system_prompt.value,
            output_format: benchmarkEditor.elements.output_format.value,
            pass_threshold: Number(benchmarkEditor.elements.pass_threshold.value),
            dataset_version_id: benchmarkEditor.elements.dataset_version_id.value || null,
            rules: JSON.parse(benchmarkEditor.elements.rules.value),
            output_schema: schemaRaw ? JSON.parse(schemaRaw) : null,
          }),
        });
        showResult("editor-result", "Draft saved.");
      } catch (error) { showResult("editor-result", error.message); }
    });
    benchmarkEditor.querySelector("[data-publish]").addEventListener("click", async () => {
      try {
        const version = await api("POST", `/api/benchmarks/${id}/versions`, { body: "{}" });
        showResult("editor-result", `Published version ${version.version}.`);
        window.location.reload();
      } catch (error) { showResult("editor-result", error.message); }
    });
  }
});