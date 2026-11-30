const fileInput = document.getElementById("file-input");
const dropZone = document.getElementById("drop-zone");
const browseButton = document.getElementById("browse-button");
const selectedFilePanel = document.getElementById("selected-file");
const selectedFileName = document.getElementById("selected-file-name");
const selectedFileSize = document.getElementById("selected-file-size");
const removeSelectedButton = document.getElementById("remove-selected-button");
const uploadButton = document.getElementById("upload-button");
const uploadButtonLabel = document.getElementById("upload-button-label");
const uploadProgress = document.getElementById("upload-progress");
const uploadError = document.getElementById("upload-error");
const uploadSuccess = document.getElementById("upload-success");

const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content || "";
const allowedExtensions = [".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".webp"];
const maxFileSize = 25 * 1024 * 1024;

let pendingFile = null;
let isUploading = false;

const introStage = document.getElementById("intro-stage");
const uploadStage = document.getElementById("upload-stage");
const navIntro = document.getElementById("nav-intro");
const navUpload = document.getElementById("nav-upload");
const startWorkButton = document.getElementById("start-work-button");
const backToIntroButton = document.getElementById("back-to-intro");

function showStage(stage, updateHash = true) {
  const showUpload = stage === "upload";
  introStage.hidden = showUpload;
  uploadStage.hidden = !showUpload;
  navIntro.classList.toggle("active", !showUpload);
  navUpload.classList.toggle("active", showUpload);
  if (updateHash) history.replaceState(null, "", showUpload ? "#upload" : "#intro");
  window.scrollTo({ top: 0, behavior: "smooth" });
}

startWorkButton.addEventListener("click", () => showStage("upload"));
navUpload.addEventListener("click", (event) => { event.preventDefault(); showStage("upload"); });
navIntro.addEventListener("click", (event) => { event.preventDefault(); showStage("intro"); });
backToIntroButton.addEventListener("click", () => showStage("intro"));

if (window.location.hash === "#upload") showStage("upload", false);
else showStage("intro", false);

function formatBytes(bytes) {
  if (bytes < 1024) return `${bytes} Б`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} КБ`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} МБ`;
}

function showError(message) {
  uploadError.textContent = message;
  uploadError.hidden = false;
  uploadSuccess.hidden = true;
}

function clearMessages() {
  uploadError.hidden = true;
  uploadSuccess.hidden = true;
  uploadError.textContent = "";
  uploadSuccess.textContent = "";
}

function setBusy(busy) {
  isUploading = busy;
  uploadProgress.hidden = !busy;
  uploadButton.disabled = busy || !pendingFile;
  browseButton.disabled = busy;
  removeSelectedButton.disabled = busy;
  fileInput.disabled = busy;
  uploadButtonLabel.textContent = busy ? "Загружаем…" : "Загрузить изображение";
  uploadButton.querySelector(".button-spinner").hidden = !busy;
}

function selectFile(file) {
  clearMessages();
  if (!file) return;

  pendingFile = null;
  selectedFilePanel.hidden = true;
  uploadButton.disabled = true;

  const dot = file.name.lastIndexOf(".");
  const extension = dot >= 0 ? file.name.slice(dot).toLowerCase() : "";

  if (!allowedExtensions.includes(extension)) {
    showError("Формат не поддерживается. Выберите PNG, JPG, BMP, TIFF или WEBP.");
    return;
  }
  if (file.size === 0) {
    showError("Выбранный файл пуст.");
    return;
  }
  if (file.size > maxFileSize) {
    showError("Размер файла превышает допустимые 25 МБ.");
    return;
  }

  pendingFile = file;
  selectedFileName.textContent = file.name;
  selectedFileSize.textContent = formatBytes(file.size);
  selectedFilePanel.hidden = false;
  uploadButton.disabled = false;
}

function clearPendingFile() {
  pendingFile = null;
  fileInput.value = "";
  selectedFilePanel.hidden = true;
  uploadButton.disabled = true;
  clearMessages();
}

function chooseFile() {
  if (!isUploading) fileInput.click();
}

browseButton.addEventListener("click", (event) => {
  event.stopPropagation();
  chooseFile();
});

dropZone.addEventListener("click", (event) => {
  if (event.target.closest("button")) return;
  chooseFile();
});

dropZone.addEventListener("keydown", (event) => {
  if (event.key === "Enter" || event.key === " ") {
    event.preventDefault();
    chooseFile();
  }
});

fileInput.addEventListener("change", () => {
  if (fileInput.files && fileInput.files[0]) selectFile(fileInput.files[0]);
});

removeSelectedButton.addEventListener("click", clearPendingFile);

["dragenter", "dragover"].forEach((eventName) => {
  dropZone.addEventListener(eventName, (event) => {
    event.preventDefault();
    event.stopPropagation();
    if (!isUploading) dropZone.classList.add("dragover");
  });
});

["dragleave", "drop"].forEach((eventName) => {
  dropZone.addEventListener(eventName, (event) => {
    event.preventDefault();
    event.stopPropagation();
    dropZone.classList.remove("dragover");
  });
});

dropZone.addEventListener("drop", (event) => {
  const file = event.dataTransfer.files && event.dataTransfer.files[0];
  if (file) {
    fileInput.files = event.dataTransfer.files;
    selectFile(file);
  }
});

uploadButton.addEventListener("click", uploadSelectedFile);

async function uploadSelectedFile() {
  if (!pendingFile || isUploading) return;

  clearMessages();
  const file = pendingFile;
  const formData = new FormData();
  formData.append("image", file);

  setBusy(true);

  try {
    const response = await fetch("/api/upload", {
      method: "POST",
      headers: { "X-CSRF-Token": csrfToken },
      body: formData
    });

    let data;
    try {
      data = await response.json();
    } catch {
      throw new Error("Сервер вернул некорректный ответ. Обновите страницу и попробуйте снова.");
    }

    if (!response.ok || !data.ok) {
      if (response.status === 401) {
        window.location.href = "/login";
        return;
      }
      throw new Error(data.error || "Не удалось загрузить изображение.");
    }

    pendingFile = null;
    fileInput.value = "";
    selectedFilePanel.hidden = true;
    uploadSuccess.textContent = "Изображение проверено. Переходим к просмотру результата…";
    uploadSuccess.hidden = false;

    // Следующий этап открывается в этой же вкладке браузера.
    window.location.assign(data.result_url);
  } catch (error) {
    showError(error.message || "Произошла ошибка при загрузке файла.");
  } finally {
    setBusy(false);
  }
}
