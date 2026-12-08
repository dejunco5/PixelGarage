// Browsers can't write to the device camera roll, so "saving" an image means
// triggering a download. Remote URLs (e.g. R2) ignore the <a download> name
// cross-origin, so fetch them as a blob first; data URLs download directly.
export async function downloadImage(src, filename) {
  if (!src) return false;
  const name = filename || `pixelgarage-${Date.now()}.png`;
  try {
    let href = src;
    let revoke = null;
    if (!src.startsWith("data:")) {
      const res = await fetch(src, { mode: "cors" });
      const blob = await res.blob();
      href = URL.createObjectURL(blob);
      revoke = href;
    }
    const a = document.createElement("a");
    a.href = href;
    a.download = name;
    document.body.appendChild(a);
    a.click();
    a.remove();
    if (revoke) setTimeout(() => URL.revokeObjectURL(revoke), 1000);
    return true;
  } catch {
    return false;
  }
}

// "2019 Ford F-150" -> "2019-ford-f-150" for a friendly saved filename.
export function vehicleFilename(item, suffix = "", ext = "png") {
  const parts = [item?.year, item?.make, item?.model].filter(
    (x) => x && !["unknown", "none"].includes(String(x).toLowerCase())
  );
  const base = parts.join(" ").trim().toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
  return `${base || "pixelgarage"}${suffix ? `-${suffix}` : ""}.${ext}`;
}
