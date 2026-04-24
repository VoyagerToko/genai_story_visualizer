import { initUploader } from "./components/uploader.js";
import { getSelectedText, initViewer, setViewerText } from "./components/viewer.js";
import { clearScenes, renderScenes } from "./components/scenePanel.js";

const uploadRoot = document.getElementById("upload-root");
const viewerRoot = document.getElementById("viewer-root");
const scenesRoot = document.getElementById("scenes-root");
const statusEl = document.getElementById("status");
const styleSelect = document.getElementById("styleSelect");
const visualizeBtn = document.getElementById("visualizeBtn");

const state = {
  bookId: null,
  scenes: [],
  images: [],
};

function setStatus(message, isError = false) {
  statusEl.textContent = message;
  statusEl.classList.toggle("error", isError);
  statusEl.classList.toggle("muted", !isError);
}

async function parseApiResponse(response) {
  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    return response.json();
  }
  return { detail: await response.text() };
}

async function visualizeSelection() {
  const selectedText = getSelectedText();
  if (!selectedText.trim()) {
    setStatus("Highlight some text in the viewer first.", true);
    return;
  }

  visualizeBtn.disabled = true;
  setStatus("Generating scenes and images...");

  try {
    const response = await fetch("/visualize", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        text: selectedText,
        style: styleSelect.value,
        top_k: 5,
        max_scenes: 3,
      }),
    });

    const data = await parseApiResponse(response);
    if (!response.ok) {
      throw new Error(data.detail || "Failed to generate visuals.");
    }

    state.scenes = data.scenes || [];
    state.images = data.images || [];

    renderScenes(scenesRoot, state.scenes);
    setStatus(`Generated ${state.images.length} image(s).`);
  } catch (error) {
    setStatus(error.message || "Unexpected visualization error.", true);
  } finally {
    visualizeBtn.disabled = false;
  }
}

initViewer(viewerRoot);
clearScenes(scenesRoot);

initUploader(uploadRoot, {
  onStatus: setStatus,
  onUploaded: (data) => {
    state.bookId = data.book_id;
    state.scenes = [];
    state.images = [];

    setViewerText(data.text || "");
    clearScenes(scenesRoot);

    setStatus(`Uploaded and indexed ${data.chunks_count} chunk(s).`);
  },
});

visualizeBtn.addEventListener("click", visualizeSelection);
