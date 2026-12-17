// Downscale a picked/captured image file to a JPEG data URL (keeps uploads small).
const MAX_UPLOAD_DIM = 1280;
export async function downscaleImage(file, maxDim = MAX_UPLOAD_DIM, quality = 0.82) {
  let bitmap;
  try {
    bitmap = await createImageBitmap(file, { imageOrientation: "from-image" });
  } catch {
    bitmap = await createImageBitmap(file);
  }
  const { width, height } = bitmap;
  const scale = Math.min(1, maxDim / Math.max(width, height));
  const w = Math.max(1, Math.round(width * scale));
  const h = Math.max(1, Math.round(height * scale));
  const canvas = document.createElement("canvas");
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext("2d");
  ctx.fillStyle = "#fff"; // flatten any alpha so JPEG doesn't render it black
  ctx.fillRect(0, 0, w, h);
  ctx.drawImage(bitmap, 0, 0, w, h);
  bitmap.close?.();
  return canvas.toDataURL("image/jpeg", quality);
}

// Multipart body for photo uploads (Phase 21): the photo travels as a file, the other fields as one JSON part.
export async function photoForm(image, payload) {
  const dataUrl = image.startsWith("data:") ? image : `data:image/jpeg;base64,${image}`;
  const blob = await (await fetch(dataUrl)).blob();
  const form = new FormData();
  form.append("image", blob, blob.type === "image/png" ? "photo.png" : "photo.jpg");
  form.append("payload", JSON.stringify(payload));
  return form;
}
