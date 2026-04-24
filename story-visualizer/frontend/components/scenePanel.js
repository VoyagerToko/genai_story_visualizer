function escapeHtml(value) {
  return value
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

export function clearScenes(root) {
  root.innerHTML = '<p class="muted">No scenes generated yet.</p>';
}

export function renderScenes(root, scenes) {
  if (!Array.isArray(scenes) || scenes.length === 0) {
    clearScenes(root);
    return;
  }

  root.innerHTML = scenes
    .map((item, index) => {
      const scene = item.scene || {};
      const characters = Array.isArray(scene.characters) ? scene.characters.join(", ") : "unknown";
      const actions = Array.isArray(scene.actions) ? scene.actions.join(", ") : "observe";

      return `
        <article class="scene-card">
          <div class="scene-image-wrap">
            <img src="${escapeHtml(item.image)}" alt="Generated scene ${index + 1}">
          </div>
          <div class="scene-body">
            <h3>Scene ${index + 1}</h3>
            <p><strong>Characters:</strong> ${escapeHtml(characters)}</p>
            <p><strong>Environment:</strong> ${escapeHtml(scene.environment || "undefined setting")}</p>
            <p><strong>Mood:</strong> ${escapeHtml(scene.mood || "neutral")}</p>
            <p><strong>Actions:</strong> ${escapeHtml(actions)}</p>
            <p><strong>Camera:</strong> ${escapeHtml(scene.camera || "wide shot")}</p>
            <details>
              <summary>Prompt</summary>
              <p class="prompt">${escapeHtml(item.prompt || "")}</p>
            </details>
          </div>
        </article>
      `;
    })
    .join("");
}
