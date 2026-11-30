const image = document.getElementById("result-image");
const viewport = document.getElementById("result-viewport");
const loading = document.getElementById("image-loading");
const imageError = document.getElementById("image-error");
const zoomValue = document.getElementById("zoom-value");

const fitButton = document.getElementById("fit-button");
const zoomOutButton = document.getElementById("zoom-out-button");
const zoomInButton = document.getElementById("zoom-in-button");
const actualSizeButton = document.getElementById("actual-size-button");

let zoom = 1;
let fitZoom = 1;

function updateZoomLabel() {
  zoomValue.textContent = `${Math.round(zoom * 100)}%`;
}

function renderZoom() {
  if (!image.naturalWidth || !image.naturalHeight) return;
  image.style.width = `${Math.round(image.naturalWidth * zoom)}px`;
  image.style.height = `${Math.round(image.naturalHeight * zoom)}px`;
  updateZoomLabel();
}

function fitImage() {
  if (!image.naturalWidth || !image.naturalHeight) return;
  const rect = viewport.getBoundingClientRect();
  const availableWidth = Math.max(100, rect.width - 48);
  const availableHeight = Math.max(100, rect.height - 48);
  fitZoom = Math.min(
    availableWidth / image.naturalWidth,
    availableHeight / image.naturalHeight,
    1
  );
  zoom = Math.max(0.05, fitZoom);
  renderZoom();
}

function changeZoom(delta) {
  zoom = Math.min(4, Math.max(0.05, zoom + delta));
  renderZoom();
}

image.addEventListener("load", () => {
  loading.hidden = true;
  image.classList.add("visible");
  fitImage();
});

image.addEventListener("error", () => {
  loading.hidden = true;
  imageError.hidden = false;
});

fitButton.addEventListener("click", fitImage);
actualSizeButton.addEventListener("click", () => {
  zoom = 1;
  renderZoom();
});
zoomInButton.addEventListener("click", () => changeZoom(0.1));
zoomOutButton.addEventListener("click", () => changeZoom(-0.1));

window.addEventListener("resize", () => {
  if (image.naturalWidth && zoom <= fitZoom + 0.001) fitImage();
});

if (image.complete && image.naturalWidth) {
  loading.hidden = true;
  image.classList.add("visible");
  requestAnimationFrame(fitImage);
}
