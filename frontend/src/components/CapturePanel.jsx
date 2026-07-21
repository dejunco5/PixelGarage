import { useState, useRef, useCallback } from "react";
import Webcam from "react-webcam";
import { Upload, Camera, Aperture, X, ImageUp, Lock } from "lucide-react";

const stripPrefix = (dataUrl) => dataUrl.split(",")[1] || dataUrl;

const RIGHTS_KEY = "pg-upload-rights";

// On mobile we prefer the OS camera app (real zoom/flash/focus) over the
// in-browser webcam. Detected once at module load.
const IS_MOBILE =
  typeof navigator !== "undefined" && /Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent);

// Generic, license-free demo car shown pre-loaded for demo-mode visitors.
const DEMO_PHOTO =
  "https://static.prod-images.emergentagent.com/jobs/2a839995-1bc2-4028-83b8-caa0eddbde65/images/3e151905e1efe0e3cc7cac5bd2d60272468d2877e92db917f9d19bad9e1623c9.png";

export default function CapturePanel({ onImage, demo = false }) {
  const [mode, setMode] = useState(IS_MOBILE ? "camera" : "upload");
  const [preview, setPreview] = useState(demo ? DEMO_PHOTO : null);
  const [camReady, setCamReady] = useState(false);
  const [rightsAccepted, setRightsAccepted] = useState(() => {
    try {
      return localStorage.getItem(RIGHTS_KEY) === "1";
    } catch {
      return false;
    }
  });
  const webcamRef = useRef(null);
  const fileRef = useRef(null);
  const nativeCamRef = useRef(null);

  const toggleRights = (checked) => {
    setRightsAccepted(checked);
    try {
      if (checked) localStorage.setItem(RIGHTS_KEY, "1");
      else localStorage.removeItem(RIGHTS_KEY);
    } catch {
      /* ignore */
    }
  };

  const readFile = (file) => {
    if (!file || !file.type.startsWith("image/")) return;
    const reader = new FileReader();
    reader.onload = () => setPreview(reader.result);
    reader.readAsDataURL(file);
  };

  const onDrop = (e) => {
    e.preventDefault();
    readFile(e.dataTransfer.files?.[0]);
  };

  const capture = useCallback(() => {
    const shot = webcamRef.current?.getScreenshot();
    if (shot) setPreview(shot);
  }, []);

  const confirm = () => {
    if (preview && (rightsAccepted || demo)) onImage(stripPrefix(preview));
  };

  return (
    <section data-testid="capture-panel">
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
            setPreview(null);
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
            setPreview(null);
          }}
        >
          {demo ? <Lock className="h-4 w-4" /> : <Camera className="h-4 w-4" />} {IS_MOBILE ? "Camera" : "Live Camera"}
        </button>
      </div>

      {/* Native camera capture (mobile): opens the OS camera app for a single photo. */}
      <input
        ref={nativeCamRef}
        data-testid="native-camera-input"
        type="file"
        accept="image/*"
        capture="environment"
        className="hidden"
        onChange={(e) => readFile(e.target.files?.[0])}
      />

      {demo && (
        <p data-testid="demo-camera-note" className="-mt-3 mb-4 flex items-center gap-1.5 font-nunito text-xs text-muted-foreground">
          <Lock className="h-3.5 w-3.5 text-primary" />
          Upload and camera are only available after signing up.
        </p>
      )}

      <div className="card-cozy overflow-hidden p-0">
        {preview ? (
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
                onClick={() => setPreview(null)}
                className="absolute right-3 top-3 z-10 flex h-9 w-9 items-center justify-center rounded-xl border-2 border-b-4 border-border bg-card text-foreground transition-transform duration-150 hover:bg-destructive hover:text-destructive-foreground active:translate-y-1 active:border-b-2"
              >
                <X className="h-4 w-4" />
              </button>
            )}
          </div>
        ) : mode === "upload" ? (
          <div
            data-testid="dropzone"
            onDrop={onDrop}
            onDragOver={(e) => e.preventDefault()}
            onClick={() => fileRef.current?.click()}
            className="m-4 flex min-h-[320px] cursor-pointer flex-col items-center justify-center gap-4 rounded-2xl border-4 border-dashed border-border bg-muted/50 p-10 text-center transition-transform duration-200 hover:-translate-y-0.5 hover:bg-muted"
          >
            <span className="flex h-16 w-16 items-center justify-center rounded-2xl bg-primary/15 text-primary">
              <ImageUp className="h-8 w-8" />
            </span>
            <p className="font-fredoka text-xl font-semibold text-foreground">
              Drop a photo or click
            </p>
            <p className="font-vt323 text-base uppercase tracking-widest text-muted-foreground">
              JPG · PNG · WEBP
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
        ) : IS_MOBILE ? (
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
            <p className="font-vt323 text-base uppercase tracking-widest text-muted-foreground">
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
        ) : (
          <div className="relative min-h-[320px]">
            <Webcam
              ref={webcamRef}
              audio={false}
              screenshotFormat="image/jpeg"
              videoConstraints={{ facingMode: "environment" }}
              onUserMedia={() => setCamReady(true)}
              className="max-h-[460px] w-full object-cover"
            />
            <div className="pointer-events-none absolute inset-0 flex items-center justify-center">
              <div className="h-28 w-40 rounded-2xl border-4 border-primary/70" />
            </div>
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
              I confirm I own or have the right to use this image, and I grant PixelGarage a
              license to generate, store, and display the resulting pixel-art sprite.
            </span>
          </label>
        )}

        <div className="flex flex-wrap gap-3">
          {preview ? (
            <button
              data-testid="analyze-btn"
              onClick={confirm}
              disabled={!rightsAccepted && !demo}
              title={!rightsAccepted && !demo ? "Please confirm image rights to continue" : undefined}
              className="btn-primary-cozy flex items-center gap-2 px-6 py-3 text-base disabled:cursor-not-allowed disabled:opacity-50"
            >
              <Aperture className="h-4 w-4" /> Scan &amp; Analyze
            </button>
          ) : mode === "camera" && !IS_MOBILE ? (
            <button
              data-testid="capture-btn"
              disabled={!camReady}
              onClick={capture}
              className="btn-ghost-cozy flex items-center gap-2 px-6 py-3 text-base disabled:opacity-50"
            >
              <Camera className="h-4 w-4" /> Capture Frame
            </button>
          ) : null}
        </div>
      </div>
    </section>
  );
}
