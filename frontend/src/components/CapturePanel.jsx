import { useState, useRef, useEffect } from "react";
import exifr from "exifr";
import { Upload, Camera, X, ImageUp, Lock, Check, Loader2 } from "lucide-react";
import { useSettings } from "@/context/SettingsContext";
import ShareImageButton from "@/components/ShareImageButton";

const stripPrefix = (dataUrl) => dataUrl.split(",")[1] || dataUrl;

// Browsers can't write to the device camera roll; the closest we can do is
// download the captured photo (phones then offer "Save to Photos").
function downloadPhoto(dataUrl) {
  try {
    const a = document.createElement("a");
    a.href = dataUrl;
    a.download = `art-garage-${Date.now()}.jpg`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    return true;
  } catch {
    return false;
  }
}

// Downscale + re-encode an uploaded/captured photo to a bounded JPEG BEFORE it
// hits the network. Full-resolution phone photos (4-8 MB) make both the upload
// AND the server-side sprite generation slow; live-camera shots are already
// small, which is why uploads felt much slower. EXIF is read separately from
// the original file, so re-encoding here is safe.
const MAX_UPLOAD_DIM = 1280;
async function downscaleImage(file, maxDim = MAX_UPLOAD_DIM, quality = 0.82) {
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

// iOS photos are often HEIC/HEIF, which most browsers can't decode or preview.
// Detect them and convert to JPEG (via heic2any, loaded on demand) before use.
const isHeic = (file) =>
  /image\/hei(c|f)/i.test(file?.type || "") || /\.(heic|heif)$/i.test(file?.name || "");

async function toDisplayBlob(file) {
  if (!isHeic(file)) return file;
  const { default: heic2any } = await import("heic2any");
  const out = await heic2any({ blob: file, toType: "image/jpeg", quality: 0.9 });
  return Array.isArray(out) ? out[0] : out;
}

const RIGHTS_KEY = "pg-upload-rights";
const TAB_KEY = "pg-capture-tab"; // Android: remember last used Upload/Camera tab

// Platform detection (once at module load) decides the capture UI:
//   Android -> Upload + Camera tabs (Android's upload picker isn't a reliable
//              way to reach the camera, so the dedicated tab stays);
//   iOS     -> single picker (its file input already offers Take Photo + Library);
//   desktop -> single file upload (no in-browser webcam).
const UA = typeof navigator !== "undefined" ? navigator.userAgent : "";
const IS_ANDROID = /Android/i.test(UA);
const IS_IOS =
  /iPhone|iPad|iPod/i.test(UA) ||
  (typeof navigator !== "undefined" && navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);

// Generic, license-free demo car shown pre-loaded for demo-mode visitors.
const DEMO_PHOTO = "/demo/demo-photo.png";

export default function CapturePanel({ onChange, demo = false, initialImage = null, initialMeta = null }) {
  const [mode, setMode] = useState(() => {
    if (!IS_ANDROID) return "upload";
    try {
      const v = localStorage.getItem(TAB_KEY);
      return v === "upload" || v === "camera" ? v : "camera";
    } catch {
      return "camera";
    }
  });
  const [preview, setPreview] = useState(demo ? DEMO_PHOTO : (initialImage || null));
  // Where the current preview came from — a live-camera shot can be saved to the device.
  const [source, setSource] = useState(null);
  const [processing, setProcessing] = useState(false); // converting/downscaling a photo
  const [saved, setSaved] = useState(false);
  const { settings } = useSettings();

  const savePhoto = (dataUrl) => {
    if (downloadPhoto(dataUrl)) {
      setSaved(true);
      setTimeout(() => setSaved(false), 2500);
    }
  };
  // Date/GPS pulled from an uploaded photo's EXIF (null when unavailable).
  const [meta, setMeta] = useState(initialMeta || null);
  const [rightsAccepted, setRightsAccepted] = useState(() => {
    try {
      return localStorage.getItem(RIGHTS_KEY) === "1";
    } catch {
      return false;
    }
  });
  const fileRef = useRef(null);
  const nativeCamRef = useRef(null);

  // Lift the selected image + scan-readiness to the parent so the single
  // "Scan & Analyze" button can live at the bottom, after all the choices.
  const onChangeRef = useRef(onChange);
  onChangeRef.current = onChange;
  useEffect(() => {
    onChangeRef.current?.({
      image: preview ? stripPrefix(preview) : null,
      preview: preview || null,
      canScan: !!preview && (rightsAccepted || demo),
      meta,
    });
  }, [preview, rightsAccepted, demo, meta]);

  const toggleRights = (checked) => {
    setRightsAccepted(checked);
    try {
      if (checked) localStorage.setItem(RIGHTS_KEY, "1");
      else localStorage.removeItem(RIGHTS_KEY);
    } catch {
      /* ignore */
    }
  };

  // Pull EXIF date + GPS from an uploaded photo (best-effort; absent on camera shots).
  const extractMeta = async (file) => {
    try {
      const d = await exifr.parse(file, { gps: true });
      const taken = d?.DateTimeOriginal || d?.CreateDate || null;
      const capturedAt = taken ? new Date(taken).toISOString() : null;
      const gps = d?.latitude != null && d?.longitude != null ? { lat: d.latitude, lng: d.longitude } : null;
      setMeta(capturedAt || gps ? { capturedAt, gps } : null);
    } catch {
      setMeta(null);
    }
  };

  const readFile = async (file, src = "upload") => {
    const looksImage = file && (file.type?.startsWith("image/") || isHeic(file));
    if (!looksImage) return;
    extractMeta(file); // read EXIF from the ORIGINAL file (before convert/re-encode)
    setProcessing(true);
    try {
      const blob = await toDisplayBlob(file); // HEIC/HEIF -> JPEG when needed
      const dataUrl = await downscaleImage(blob);
      setPreview(dataUrl);
      setSource(src);
      if (src === "camera" && settings.autoSaveLivePhotos) savePhoto(dataUrl);
    } catch {
      // Conversion/decode failed — fall back to the original so the user still
      // gets a preview (non-HEIC) and a clear backend message.
      const reader = new FileReader();
      reader.onload = () => {
        setPreview(reader.result);
        setSource(src);
      };
      reader.readAsDataURL(file);
    } finally {
      setProcessing(false);
    }
  };

  const onDrop = (e) => {
    e.preventDefault();
    readFile(e.dataTransfer.files?.[0]);
  };

  // Let the member paste an image (Ctrl/Cmd+V) while the upload dropzone is shown.
  const pasteReady = mode === "upload" && !preview && !processing && !demo;
  useEffect(() => {
    if (!pasteReady) return;
    const onPaste = (e) => {
      const item = [...(e.clipboardData?.items || [])].find((it) => it.type.startsWith("image/"));
      if (!item) return;
      e.preventDefault();
      readFile(item.getAsFile());
    };
    document.addEventListener("paste", onPaste);
    return () => document.removeEventListener("paste", onPaste);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pasteReady]);

  return (
    <section data-testid="capture-panel">
      {IS_ANDROID && (
      <div className="mb-5 flex gap-3">
        <button
          data-testid="tab-upload"
          disabled={demo}
          title={demo ? "Upload is only available after signing up" : undefined}
          className={`flex items-center gap-2 px-5 py-2.5 ${
            demo
              ? "btn-ghost-cozy cursor-not-allowed opacity-50"
              : mode === "upload"
              ? "btn-primary-cozy"
              : "btn-ghost-cozy"
          }`}
          onClick={() => {
            if (demo) return;
            setMode("upload");
            try { localStorage.setItem(TAB_KEY, "upload"); } catch { /* ignore */ }
            setPreview(null);
            setMeta(null);
            setSource(null);
          }}
        >
          {demo ? <Lock className="h-4 w-4" /> : <Upload className="h-4 w-4" />} Upload
        </button>
        <button
          data-testid="tab-camera"
          disabled={demo}
          title={demo ? "Camera is only available after signing up" : undefined}
          className={`flex items-center gap-2 px-5 py-2.5 ${
            demo
              ? "btn-ghost-cozy cursor-not-allowed opacity-50"
              : mode === "camera"
              ? "btn-primary-cozy"
              : "btn-ghost-cozy"
          }`}
          onClick={() => {
            if (demo) return;
            setMode("camera");
            try { localStorage.setItem(TAB_KEY, "camera"); } catch { /* ignore */ }
            setPreview(null);
            setMeta(null);
            setSource(null);
          }}
        >
          {demo ? <Lock className="h-4 w-4" /> : <Camera className="h-4 w-4" />} Camera
        </button>
      </div>
      )}

      {/* Native camera capture (Android tab): opens the OS camera app for a single photo. */}
      <input
        ref={nativeCamRef}
        data-testid="native-camera-input"
        type="file"
        accept="image/*"
        capture="environment"
        className="hidden"
        onChange={(e) => readFile(e.target.files?.[0], "camera")}
      />

      {demo && (
        <p data-testid="demo-camera-note" className="-mt-3 mb-4 flex items-center gap-1.5 font-nunito text-xs text-muted-foreground">
          <Lock className="h-3.5 w-3.5 text-primary" />
          Adding a photo is only available after signing up.
        </p>
      )}

      <div className="card-cozy overflow-hidden p-0">
        {processing && !preview ? (
          <div
            data-testid="processing-panel"
            className="m-4 flex min-h-[320px] flex-col items-center justify-center gap-4 rounded-2xl border-4 border-dashed border-border bg-muted/50 p-10 text-center"
          >
            <Loader2 className="h-10 w-10 animate-spin text-primary" />
            <p className="font-fredoka text-xl font-semibold text-foreground">Processing photo…</p>
            <p className="font-vt323 text-[14px] uppercase tracking-widest text-muted-foreground">
              Converting for preview
            </p>
          </div>
        ) : preview ? (
          <div className="relative">
            <img
              src={preview}
              alt="preview"
              data-testid="capture-preview"
              className="max-h-[460px] w-full bg-muted object-contain"
            />
            {!demo && (
              <button
                data-testid="clear-preview"
                onClick={() => { setPreview(null); setMeta(null); setSource(null); }}
                className="absolute right-3 top-3 z-10 flex h-9 w-9 items-center justify-center rounded-xl border-2 border-b-4 border-border bg-card text-foreground transition-transform duration-150 hover:bg-destructive hover:text-destructive-foreground active:translate-y-1 active:border-b-2"
              >
                <X className="h-4 w-4" />
              </button>
            )}
            {!demo && source === "camera" && (
              <div className="absolute bottom-3 right-3 z-10">
                <ShareImageButton
                  src={preview}
                  filename={`art-garage-${Date.now()}.jpg`}
                  name="photo"
                  label="Share photo"
                  testid="share-photo-btn"
                  className="flex items-center gap-2 rounded-xl border-2 border-b-4 border-border bg-card px-3 py-2 font-fredoka text-sm font-semibold text-foreground transition-transform duration-150 hover:bg-muted active:translate-y-1 active:border-b-2"
                />
              </div>
            )}
            {!demo && saved && (
              <div
                data-testid="photo-saved-badge"
                className="absolute left-3 top-3 z-10 flex items-center gap-1.5 rounded-full border-2 border-green-600/60 bg-green-600/90 px-3 py-1.5 font-fredoka text-sm font-semibold text-white shadow-sm"
              >
                <Check className="h-4 w-4" /> Saved
              </div>
            )}
          </div>
        ) : mode === "upload" ? (
          <div
            data-testid="dropzone"
            role="button"
            tabIndex={0}
            onDrop={onDrop}
            onDragOver={(e) => e.preventDefault()}
            onClick={() => fileRef.current?.click()}
            onKeyDown={(e) => {
              if (e.key === "Enter" || e.key === " ") {
                e.preventDefault();
                fileRef.current?.click();
              }
            }}
            className="m-4 flex min-h-[320px] cursor-pointer flex-col items-center justify-center gap-4 rounded-2xl border-4 border-dashed border-border bg-muted/50 p-10 text-center transition-transform duration-200 hover:-translate-y-0.5 hover:bg-muted"
          >
            <span className="flex h-16 w-16 items-center justify-center rounded-2xl bg-primary/15 text-primary">
              <ImageUp className="h-8 w-8" />
            </span>
            <p className="font-fredoka text-xl font-semibold text-foreground">
              {IS_IOS ? "Tap to take or choose a photo" : "Drop, paste, or click"}
            </p>
            <p className="font-vt323 text-[14px] uppercase tracking-widest text-muted-foreground">
              {IS_IOS ? "Camera · Photo Library" : "JPG · PNG · WEBP"}
            </p>
            <input
              ref={fileRef}
              data-testid="file-input"
              type="file"
              accept="image/*"
              className="hidden"
              onChange={(e) => readFile(e.target.files?.[0])}
            />
          </div>
        ) : (
          <div
            data-testid="native-camera-panel"
            className="m-4 flex min-h-[320px] flex-col items-center justify-center gap-4 rounded-2xl border-4 border-dashed border-border bg-muted/50 p-10 text-center"
          >
            <span className="flex h-16 w-16 items-center justify-center rounded-2xl bg-primary/15 text-primary">
              <Camera className="h-8 w-8" />
            </span>
            <p className="font-fredoka text-xl font-semibold text-foreground">
              Open your camera
            </p>
            <p className="font-vt323 text-[14px] uppercase tracking-widest text-muted-foreground">
              Native controls · zoom · flash · focus
            </p>
            <button
              type="button"
              data-testid="open-native-camera"
              onClick={() => nativeCamRef.current?.click()}
              className="btn-primary-cozy flex items-center gap-2 px-6 py-3 text-base"
            >
              <Camera className="h-4 w-4" /> Open Camera
            </button>
          </div>
        )}
      </div>

      <div className="mt-5 flex flex-col gap-4">
        {!demo && (
          <label
            data-testid="upload-rights-label"
            className="flex cursor-pointer items-start gap-3 rounded-xl border-2 border-border bg-card p-4 font-nunito text-sm leading-relaxed text-foreground"
          >
            <input
              data-testid="upload-rights-checkbox"
              type="checkbox"
              checked={rightsAccepted}
              onChange={(e) => toggleRights(e.target.checked)}
              className="mt-0.5 h-4 w-4 shrink-0 accent-[hsl(var(--primary))]"
            />
            <span>
              I confirm I own or have the right to use this image, and I grant Art Garage a
              license to generate, store, and display the resulting artwork.
            </span>
          </label>
        )}
      </div>
    </section>
  );
}
