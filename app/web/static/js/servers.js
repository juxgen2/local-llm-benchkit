// Servers page: create forms, test/sync, filtered default selection.
// Selection saves use scope=visible so hidden rows keep their state.
(function () {
  async function api(method, path, body) {
    const response = await fetch(path, {
      method,
      headers: { "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
    if (!response.ok) {
      const detail = await response.json().catch(() => ({}));
      throw new Error(detail.error?.message || `Request failed (${response.status})`);
    }
    return response.json();
  }

  function setStatus(root, message) {
    const status = root.querySelector("[data-status]");
    if (status) status.textContent = message;
  }

  document.querySelectorAll("[data-create]").forEach((form) => {
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const data = Object.fromEntries(new FormData(form).entries());
      if (data.ram_gib) data.ram_gib = Number(data.ram_gib);
      if (data.secret_ref === "") data.secret_ref = null;
      try {
        await api("POST", `/api/${form.dataset.create}s`, data);
        window.location.reload();
      } catch (error) {
        setStatus(form, error.message);
      }
    });
  });

  document.querySelectorAll("[data-server-id]").forEach((article) => {
    const serverId = article.dataset.serverId;
    const filter = article.querySelector("[data-filter]");
    filter?.addEventListener("input", () => {
      const needle = filter.value.trim().toLowerCase();
      article.querySelectorAll("[data-model-row]").forEach((row) => {
        row.hidden = needle !== "" && !row.dataset.search.toLowerCase().includes(needle);
      });
    });
    article.querySelectorAll("[data-action]").forEach((button) => {
      button.addEventListener("click", async () => {
        try {
          if (button.dataset.action === "test") {
            const result = await api("POST", `/api/servers/${serverId}/test`);
            setStatus(article, `Reachable: ${result.models_seen} models, ${result.llm_count} LLM.`);
            return;
          }
          if (button.dataset.action === "sync") {
            const result = await api("POST", `/api/servers/${serverId}/sync`);
            setStatus(article, `Synced: ${result.models_seen} models.`);
            window.location.reload();
            return;
          }
          if (button.dataset.action === "save-defaults") {
            const visible = [...article.querySelectorAll("[data-model-row]:not([hidden])")];
            const visibleIds = visible.map((row) => row.dataset.modelId);
            const selected = visible
              .filter((row) => row.querySelector("[data-select]").checked)
              .map((row) => row.dataset.modelId);
            await api("PUT", `/api/servers/${serverId}/defaults`, {
              model_ids: selected,
              visible_model_ids: visibleIds,
            });
            setStatus(article, "Selection saved.");
          }
        } catch (error) {
          setStatus(article, error.message);
        }
      });
    });
  });
})();