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

// Compose a wallpaper-sized PNG from a sprite: the sprite's scene fills the
// frame as a blurred cover backdrop, with the crisp sprite centered on top.
// `size` sets the output dimensions (phone/tablet/desktop). Loads via a blob
// URL so the canvas isn't tainted on export.
export async function downloadWallpaper(spriteSrc, filename, size = { w: 1080, h: 2340 }, opts = {}) {
  if (!spriteSrc) return false;
  const W = size.w, H = size.h;
  const name = filename || `pixelgarage-wallpaper-${Date.now()}.png`;
  let objUrl = null;
  try {
    const res = await fetch(spriteSrc, { mode: "cors" });
    const blob = await res.blob();
    objUrl = URL.createObjectURL(blob);
    const img = await new Promise((resolve, reject) => {
      const i = new Image();
      i.onload = () => resolve(i);
      i.onerror = reject;
      i.src = objUrl;
    });

    const canvas = document.createElement("canvas");
    canvas.width = W;
    canvas.height = H;
    const ctx = canvas.getContext("2d");

    // Blurred scene backdrop (scaled to cover, slightly over-scaled to hide blur edges).
    const coverScale = Math.max(W / img.width, H / img.height) * 1.18;
    const bw = img.width * coverScale;
    const bh = img.height * coverScale;
    ctx.filter = "blur(40px)";
    ctx.drawImage(img, (W - bw) / 2, (H - bh) / 2, bw, bh);
    ctx.filter = "none";

    // Gentle top/bottom darkening for depth + contrast behind the subject.
    const grad = ctx.createLinearGradient(0, 0, 0, H);
    grad.addColorStop(0, "rgba(0,0,0,0.20)");
    grad.addColorStop(0.5, "rgba(0,0,0,0.04)");
    grad.addColorStop(1, "rgba(0,0,0,0.32)");
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, W, H);

    // Crisp sprite, centered (fit within 86% width / 70% height of the frame).
    const fit = Math.min((W * 0.86) / img.width, (H * 0.7) / img.height);
    const sw = img.width * fit;
    const sh = img.height * fit;
    ctx.drawImage(img, (W - sw) / 2, (H - sh) / 2, sw, sh);

    // Optional label: vehicle title + small PixelGarage mark, over a bottom scrim.
    if (opts.title || opts.mark) {
      try { await document.fonts.ready; } catch { /* use fallback font */ }
      const scrimH = H * 0.26;
      const sg = ctx.createLinearGradient(0, H - scrimH, 0, H);
      sg.addColorStop(0, "rgba(0,0,0,0)");
      sg.addColorStop(1, "rgba(0,0,0,0.62)");
      ctx.fillStyle = sg;
      ctx.fillRect(0, H - scrimH, W, scrimH);

      ctx.textAlign = "center";
      ctx.shadowColor = "rgba(0,0,0,0.55)";
      if (opts.title) {
        ctx.shadowBlur = Math.round(W * 0.012);
        ctx.font = `600 ${Math.round(W * 0.05)}px Fredoka, system-ui, sans-serif`;
        ctx.fillStyle = "#ffffff";
        ctx.fillText(opts.title, W / 2, H - Math.round(H * 0.085), W * 0.9);
      }
      if (opts.mark) {
        ctx.shadowBlur = Math.round(W * 0.006);
        ctx.font = `500 ${Math.round(W * 0.028)}px Fredoka, system-ui, sans-serif`;
        ctx.fillStyle = "rgba(255,255,255,0.9)";
        ctx.fillText("PixelGarage", W / 2, H - Math.round(H * 0.05));
      }
      ctx.shadowBlur = 0;
    }

    const outBlob = await new Promise((r) => canvas.toBlob(r, "image/png"));
    if (!outBlob) return false;
    const outUrl = URL.createObjectURL(outBlob);
    const a = document.createElement("a");
    a.href = outUrl;
    a.download = name;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(outUrl), 1000);
    return true;
  } catch {
    return false;
  } finally {
    if (objUrl) setTimeout(() => URL.revokeObjectURL(objUrl), 1000);
  }
}

// "1994 Mazda MX-5 Miata" (skips unknown parts) for the wallpaper label.
export function vehicleTitle(item) {
  const parts = [item?.year, item?.make, item?.model].filter(
    (x) => x && !["unknown", "none", "n/a"].includes(String(x).toLowerCase())
  );
  return parts.join(" ").trim();
}

// Wallpaper output sizes offered when saving.
export const WALLPAPER_SIZES = [
  { key: "phone", label: "Phone", sub: "1080 × 2340", w: 1080, h: 2340 },
  { key: "tablet", label: "Tablet", sub: "2048 × 2732", w: 2048, h: 2732 },
  { key: "desktop", label: "Desktop", sub: "2560 × 1440", w: 2560, h: 1440 },
];
