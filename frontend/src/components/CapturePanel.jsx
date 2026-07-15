import { useState, useRef, useCallback } from "react";
import Webcam from "react-webcam";
import { Upload, Camera, Aperture, X, ImageUp } from "lucide-react";

const stripPrefix = (dataUrl) => dataUrl.split(",")[1] || dataUrl;

export default function CapturePanel({ onImage }) {
  const [mode, setMode] = useState("upload");
  const [preview, setPreview] = useState(null);
  const [camReady, setCamReady] = useState(false);
  const webcamRef = useRef(null);
  const fileRef = useRef(null);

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
    if (preview) onImage(stripPrefix(preview));
  };

  return (
    <section data-testid="capture-panel">
      <div className="mb-5 flex gap-3">
        <button
          data-testid="tab-upload"
          className={`flex items-center gap-2 px-5 py-2.5 ${
            mode === "upload" ? "btn-primary-cozy" : "btn-ghost-cozy"
          }`}
          onClick={() => {
            setMode("upload");
            setPreview(null);
          }}
        >
          <Upload className="h-4 w-4" /> Upload
        </button>
        <button
          data-testid="tab-camera"
          className={`flex items-center gap-2 px-5 py-2.5 ${
            mode === "camera" ? "btn-primary-cozy" : "btn-ghost-cozy"
          }`}
          onClick={() => {
            setMode("camera");
            setPreview(null);
          }}
        >
          <Camera className="h-4 w-4" /> Live Camera
        </button>
      </div>

      <div className="card-cozy overflow-hidden p-0">
        {preview ? (
          <div className="relative">
            <img
              src={preview}
              alt="preview"
              data-testid="capture-preview"
              className="max-h-[460px] w-full bg-muted object-contain"
            />
            <button
              data-testid="clear-preview"
              onClick={() => setPreview(null)}
              className="absolute right-3 top-3 z-10 flex h-9 w-9 items-center justify-center rounded-xl border-2 border-b-4 border-border bg-card text-foreground transition-transform duration-150 hover:bg-destructive hover:text-destructive-foreground active:translate-y-1 active:border-b-2"
            >
              <X className="h-4 w-4" />
            </button>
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

      <div className="mt-5 flex flex-wrap gap-3">
        {preview ? (
          <button
            data-testid="analyze-btn"
            onClick={confirm}
            className="btn-primary-cozy flex items-center gap-2 px-6 py-3 text-base"
          >
            <Aperture className="h-4 w-4" /> Analyze &amp; Forge Sprite
          </button>
        ) : mode === "camera" ? (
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
    </section>
  );
}
