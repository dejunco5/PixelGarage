import { useState, useRef, useCallback } from "react";
import Webcam from "react-webcam";
import { Upload, Camera, Aperture, X, ImageUp } from "lucide-react";

const stripPrefix = (dataUrl) => dataUrl.split(",")[1] || dataUrl;

export default function CapturePanel({ onImage }) {
  const [mode, setMode] = useState("upload"); // upload | camera
  const [preview, setPreview] = useState(null);
  const [camReady, setCamReady] = useState(false);
  const webcamRef = useRef(null);
  const fileRef = useRef(null);

  const readFile = (file) => {
    if (!file) return;
    if (!file.type.startsWith("image/")) return;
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

  const tabCls = (active) =>
    `flex items-center gap-2 px-5 py-3 font-mono text-xs uppercase tracking-[0.15em] border transition-colors duration-150 ${
      active
        ? "border-cyan-400 bg-cyan-400 text-black"
        : "border-cyan-400/30 text-cyan-400 hover:border-cyan-400"
    }`;

  return (
    <section data-testid="capture-panel" className="fade-up">
      {/* Mode tabs */}
      <div className="mb-5 flex gap-3">
        <button
          data-testid="tab-upload"
          className={tabCls(mode === "upload")}
          onClick={() => {
            setMode("upload");
            setPreview(null);
          }}
        >
          <Upload className="h-4 w-4" /> Upload
        </button>
        <button
          data-testid="tab-camera"
          className={tabCls(mode === "camera")}
          onClick={() => {
            setMode("camera");
            setPreview(null);
          }}
        >
          <Camera className="h-4 w-4" /> Live Camera
        </button>
      </div>

      {/* Stage */}
      <div className="relative scanlines border border-cyan-400/30 bg-[#0b0c10]">
        {/* HUD corners */}
        <Corner pos="left-0 top-0" />
        <Corner pos="right-0 top-0" />
        <Corner pos="left-0 bottom-0" />
        <Corner pos="right-0 bottom-0" />

        {preview ? (
          <div className="relative">
            <img
              src={preview}
              alt="preview"
              data-testid="capture-preview"
              className="max-h-[460px] w-full object-contain"
            />
            <button
              data-testid="clear-preview"
              onClick={() => setPreview(null)}
              className="absolute right-3 top-3 z-10 border border-magenta-400 bg-black/70 p-2 text-white transition-colors hover:bg-[#ff00ff] hover:text-black"
              style={{ borderColor: "#ff00ff" }}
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
            className="flex min-h-[340px] cursor-pointer flex-col items-center justify-center gap-4 p-10 text-center"
          >
            <ImageUp className="h-14 w-14 text-cyan-400/70" />
            <p className="font-display text-xl font-bold tracking-tight">
              DROP IMAGE OR CLICK
            </p>
            <p className="font-mono text-xs uppercase tracking-[0.2em] text-[#4A5568]">
              JPG / PNG / WEBP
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
          <div className="relative min-h-[340px]">
            <Webcam
              ref={webcamRef}
              audio={false}
              screenshotFormat="image/jpeg"
              videoConstraints={{ facingMode: "environment" }}
              onUserMedia={() => setCamReady(true)}
              className="max-h-[460px] w-full object-cover"
            />
            {/* Reticle */}
            <div className="pointer-events-none absolute inset-0 flex items-center justify-center">
              <div className="h-24 w-24 border border-cyan-400/60" />
              <div className="absolute h-px w-8 bg-cyan-400/60" />
              <div className="absolute h-8 w-px bg-cyan-400/60" />
            </div>
            <div className="absolute left-3 top-3 font-mono text-[10px] uppercase tracking-widest text-cyan-400">
              ISO 400 · f/2.8 · REC ●
            </div>
          </div>
        )}
      </div>

      {/* Actions */}
      <div className="mt-5 flex flex-wrap gap-3">
        {preview ? (
          <button
            data-testid="analyze-btn"
            onClick={confirm}
            className="flex items-center gap-2 border border-cyan-400 bg-cyan-400 px-6 py-3 font-mono text-xs font-bold uppercase tracking-[0.15em] text-black transition-transform duration-100 hover:scale-[1.02]"
          >
            <Aperture className="h-4 w-4" /> Analyze & Forge Sprite
          </button>
        ) : mode === "camera" ? (
          <button
            data-testid="capture-btn"
            disabled={!camReady}
            onClick={capture}
            className="flex items-center gap-2 border border-cyan-400 px-6 py-3 font-mono text-xs font-bold uppercase tracking-[0.15em] text-cyan-400 transition-colors duration-150 hover:bg-cyan-400 hover:text-black disabled:opacity-40"
          >
            <Camera className="h-4 w-4" /> Capture Frame
          </button>
        ) : null}
      </div>
    </section>
  );
}

function Corner({ pos }) {
  return (
    <div
      className={`absolute ${pos} z-10 h-5 w-5`}
      style={{
        borderColor: "#00ffff",
        borderStyle: "solid",
        borderWidth: pos.includes("top")
          ? pos.includes("left")
            ? "2px 0 0 2px"
            : "2px 2px 0 0"
          : pos.includes("left")
          ? "0 0 2px 2px"
          : "0 2px 2px 0",
      }}
    />
  );
}
