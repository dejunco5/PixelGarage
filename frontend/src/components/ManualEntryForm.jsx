import { useEffect, useState } from "react";
import { Loader2, Save } from "lucide-react";
import { KINDS } from "@/lib/kind";
import { toast } from "sonner";
import { photoForm } from "@/lib/image";
import api, { formatApiError, moderationReject } from "@/lib/api";
import { VEHICLE_TYPES } from "@/lib/vehicleTypes";
import PlateBlurTool from "@/components/PlateBlurTool";
import { FieldError } from "@/components/FieldError";

const input = "w-full rounded-xl border-2 border-border bg-card px-3 py-2 font-nunito text-body outline-none focus:border-primary";

function Field({ label, children }) {
  return (
    <label className="flex flex-col gap-1">
      <span className="font-data text-body text-muted-foreground">{label}</span>
      {children}
    </label>
  );
}

// Hand-entered details for a captured photo (no AI). Saves an uncollected record for the result screen.
export default function ManualEntryForm({ image, ready, locationPayload, spottedAt, onSaved }) {
  const [f, setF] = useState({ vehicle_type: "Car", make: "", model: "", year: "", trim: "", color: "", is_toy: false, is_fictional: false });
  const [boxes, setBoxes] = useState([]);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  // Marks belong to one photo; a replacement photo starts with none.
  useEffect(() => setBoxes([]), [image]);
  const set = (k) => (e) => { setErr(""); setF((p) => ({ ...p, [k]: e.target.value })); };
  const canSave = ready && f.make.trim() && f.model.trim() && !busy;

  const save = async (e) => {
    e.preventDefault();
    if (!canSave) return;
    setBusy(true);
    setErr("");
    try {
      const body = await photoForm(image, { ...f, blur_boxes: boxes, ...locationPayload, ...(spottedAt ? { spotted_at: spottedAt } : {}) });
      const { data } = await api.post("/capture/manual/upload", body);
      onSaved(data.record);
    } catch (err) {
      const m = moderationReject(err);
      if (m) setErr(m.message);
      else toast.error(formatApiError(err.response?.data?.detail) || "Couldn't save this vehicle. Please try again.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <form data-testid="manual-entry-form" onSubmit={save} className="card-cozy mt-6 flex flex-col gap-4 p-5">
      {image && <PlateBlurTool src={`data:image/jpeg;base64,${image}`} boxes={boxes} onChange={setBoxes} />}
      <div className="grid gap-3 sm:grid-cols-2">
        <Field label="Type">
          <select data-testid="manual-type" value={f.vehicle_type} onChange={set("vehicle_type")} className={input}>
            {VEHICLE_TYPES.map((t) => <option key={t.id} value={t.id}>{t.label}</option>)}
          </select>
        </Field>
        <Field label="Year (optional)"><input data-testid="manual-year" value={f.year} onChange={set("year")} maxLength={12} placeholder="e.g. 1998" className={input} /></Field>
        <Field label="Make"><input data-testid="manual-make" value={f.make} onChange={set("make")} maxLength={60} placeholder="e.g. Toyota" className={input} required /></Field>
        <Field label="Model"><input data-testid="manual-model" value={f.model} onChange={set("model")} maxLength={80} placeholder="e.g. Supra" className={input} required /></Field>
        <Field label="Trim (optional)"><input data-testid="manual-trim" value={f.trim} onChange={set("trim")} maxLength={60} placeholder="e.g. Turbo" className={input} /></Field>
        <Field label="Colour (optional)"><input data-testid="manual-color" value={f.color} onChange={set("color")} maxLength={40} placeholder="e.g. Red" className={input} /></Field>
      </div>
      <div className="flex flex-wrap gap-2">
        {KINDS.filter((k) => k.id !== "real").map(({ id, label, Icon }) => {
          const on = f[`is_${id}`];
          return (
            <button
              key={id}
              type="button"
              data-testid={`manual-${id}-toggle`}
              aria-pressed={on}
              onClick={() => setF((p) => ({ ...p, [`is_${id}`]: !on }))}
              className={`pill-cozy${on ? " is-on" : ""}`}
            >
              <Icon className="icon-md" /> {id === "toy" ? "It's a toy" : "It's fictional"}
            </button>
          );
        })}
      </div>
      <button data-testid="manual-save-btn" type="submit" disabled={!canSave} className="btn-primary-cozy btn-lg w-full disabled:cursor-not-allowed disabled:opacity-50">
        {busy ? <Loader2 className="icon-md animate-spin" /> : <Save className="icon-md" />} Save details
      </button>
      <FieldError testid="manual-details-error" message={err} className="text-center" appeal={{ field: "details", text: [f.make, f.model, f.color, f.trim].filter(Boolean).join(" / "), context: "Vehicle details" }} />
      {!ready && <p className="-mt-2 text-center font-nunito text-detail text-muted-foreground">Add a photo and confirm image rights to save.</p>}
    </form>
  );
}
