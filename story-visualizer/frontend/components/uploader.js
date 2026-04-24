export function initUploader(root, callbacks) {
  root.innerHTML = `
    <form id="uploadForm" class="upload-form">
      <input id="storyFile" name="file" type="file" accept=".pdf,.txt,.md" required>
      <button type="submit">Upload & Index</button>
    </form>
  `;

  const form = root.querySelector("#uploadForm");
  const input = root.querySelector("#storyFile");

  form.addEventListener("submit", async (event) => {
    event.preventDefault();

    const file = input.files && input.files[0];
    if (!file) {
      callbacks.onStatus("Choose a file first.", true);
      return;
    }

    const formData = new FormData();
    formData.append("file", file);

    callbacks.onStatus("Uploading and indexing...");

    try {
      const response = await fetch("/upload", {
        method: "POST",
        body: formData,
      });

      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail || "Upload failed.");
      }

      callbacks.onUploaded(data);
      form.reset();
    } catch (error) {
      callbacks.onStatus(error.message || "Unexpected upload error.", true);
    }
  });
}
