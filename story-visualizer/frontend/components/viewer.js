let textArea = null;

export function initViewer(root) {
  root.innerHTML = `
    <label class="viewer-label" for="storyText">Story Text</label>
    <textarea
      id="storyText"
      class="viewer"
      placeholder="Upload a story to start selecting text..."
      spellcheck="false"
    ></textarea>
    <p class="muted hint">Tip: highlight a paragraph in the textarea, then click Visualize Selection.</p>
  `;

  textArea = root.querySelector("#storyText");
}

export function setViewerText(text) {
  if (!textArea) {
    return;
  }
  textArea.value = text;
  textArea.scrollTop = 0;
}

export function getSelectedText() {
  if (!textArea) {
    return "";
  }

  const start = textArea.selectionStart || 0;
  const end = textArea.selectionEnd || 0;
  if (start === end) {
    return "";
  }

  return textArea.value.slice(start, end).trim();
}
