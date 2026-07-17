import { useState } from "react";
import { toast } from "sonner";
import { LifeBuoy, ShieldCheck, Mail, Sparkles, CheckCircle2, Loader2 } from "lucide-react";
import api from "@/lib/api";

const DMCA_EMAIL = "dmca@pixelgarage.net";

const EMPTY = {
  name: "",
  email: "",
  copyrighted_work: "",
  infringing_url: "",
  description: "",
  good_faith: false,
  accuracy: false,
  signature: "",
};

export default function SupportPage() {
  const [form, setForm] = useState(EMPTY);
  const [submitting, setSubmitting] = useState(false);
  const [reference, setReference] = useState(null);

  const set = (k) => (e) =>
    setForm((f) => ({ ...f, [k]: e.target.type === "checkbox" ? e.target.checked : e.target.value }));

  const valid =
    form.name.trim() &&
    form.email.trim() &&
    form.copyrighted_work.trim() &&
    form.infringing_url.trim() &&
    form.signature.trim() &&
    form.good_faith &&
    form.accuracy;

  const submit = async (e) => {
    e.preventDefault();
    if (!valid || submitting) return;
    setSubmitting(true);
    try {
      const { data } = await api.post("/support/dmca", form);
      setReference(data.reference_id);
      toast.success("Your takedown request was received.");
      setForm(EMPTY);
    } catch (err) {
      const detail = err.response?.data?.detail;
      toast.error(typeof detail === "string" ? detail : "Could not submit your request. Please try again.");
    } finally {
      setSubmitting(false);
    }
  };

  const inputCls =
    "w-full rounded-xl border-2 border-border bg-card p-3 font-nunito text-sm text-foreground outline-none transition-colors focus:border-primary";

  return (
    <div data-testid="support-page">
      <div className="mb-3 flex items-center gap-3">
        <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary/15 text-primary">
          <LifeBuoy className="h-5 w-5" />
        </span>
        <h1 className="font-fredoka text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
          Support
        </h1>
      </div>
      <p className="mb-8 max-w-2xl font-nunito text-base text-muted-foreground">
        Need help or have a copyright concern? We're here for it. For general questions or
        to report a copyright issue, reach us any time at{" "}
        <a
          data-testid="support-contact-email"
          href={`mailto:${DMCA_EMAIL}`}
          className="font-semibold text-primary underline-offset-2 hover:underline"
        >
          {DMCA_EMAIL}
        </a>
        .
      </p>

      {/* Fan-art positioning */}
      <div
        data-testid="support-fanart-note"
        className="mb-10 flex items-start gap-3 rounded-2xl border-2 border-b-4 border-secondary/40 bg-secondary/5 p-5"
      >
        <span className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-secondary/15 text-secondary">
          <Sparkles className="h-5 w-5" />
        </span>
        <div>
          <h2 className="font-fredoka text-lg font-semibold text-foreground">
            About PixelGarage sprites
          </h2>
          <p className="mt-1 font-nunito text-sm leading-relaxed text-muted-foreground">
            The sprites PixelGarage creates are original, hand-styled pixel-art interpretations —
            personal, transformative fan art made for your own collection. They are not official
            merchandise and are not affiliated with, endorsed by, or sponsored by any vehicle
            manufacturer or brand. Brand names are used only to describe a vehicle. If you believe
            content here infringes your rights, please file a takedown request below.
          </p>
        </div>
      </div>

      {/* DMCA form */}
      <div className="mb-3 flex items-center gap-2">
        <ShieldCheck className="h-5 w-5 text-primary" />
        <h2 className="font-fredoka text-2xl font-bold text-foreground">
          DMCA takedown request
        </h2>
      </div>
      <p className="mb-6 max-w-2xl font-nunito text-sm text-muted-foreground">
        If you are the rights holder (or authorized to act on their behalf) and believe your
        copyrighted work has been used without authorization, submit this form. We review every
        request and respond promptly.
      </p>

      {reference ? (
        <div
          data-testid="dmca-success"
          className="max-w-2xl rounded-2xl border-2 border-b-4 border-primary bg-primary/10 p-6"
        >
          <div className="flex items-center gap-3">
            <CheckCircle2 className="h-6 w-6 text-primary" />
            <h3 className="font-fredoka text-xl font-bold text-foreground">Request received</h3>
          </div>
          <p className="mt-2 font-nunito text-sm text-muted-foreground">
            Thank you. Your takedown request has been logged and our team has been notified. Your
            reference ID is{" "}
            <span data-testid="dmca-reference" className="font-mono font-semibold text-foreground">
              {reference}
            </span>
            . We'll follow up at the email you provided.
          </p>
          <button
            data-testid="dmca-another-btn"
            onClick={() => setReference(null)}
            className="btn-ghost-cozy mt-5 px-5 py-2.5 text-sm"
          >
            Submit another request
          </button>
        </div>
      ) : (
        <form data-testid="dmca-form" onSubmit={submit} className="max-w-2xl">
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1.5 block font-fredoka text-sm font-semibold text-foreground">
                Your full name
              </label>
              <input
                data-testid="dmca-name"
                value={form.name}
                onChange={set("name")}
                required
                maxLength={200}
                className={inputCls}
              />
            </div>
            <div>
              <label className="mb-1.5 block font-fredoka text-sm font-semibold text-foreground">
                Your email
              </label>
              <input
                data-testid="dmca-email"
                type="email"
                value={form.email}
                onChange={set("email")}
                required
                maxLength={200}
                className={inputCls}
              />
            </div>
          </div>

          <div className="mt-4">
            <label className="mb-1.5 block font-fredoka text-sm font-semibold text-foreground">
              Describe the copyrighted work you own
            </label>
            <textarea
              data-testid="dmca-work"
              value={form.copyrighted_work}
              onChange={set("copyrighted_work")}
              required
              rows={3}
              maxLength={3000}
              placeholder="e.g. My original photograph of a 1967 Mustang, first published at…"
              className={`${inputCls} resize-y leading-relaxed`}
            />
          </div>

          <div className="mt-4">
            <label className="mb-1.5 block font-fredoka text-sm font-semibold text-foreground">
              Link to the infringing content on PixelGarage
            </label>
            <input
              data-testid="dmca-url"
              value={form.infringing_url}
              onChange={set("infringing_url")}
              required
              maxLength={1000}
              placeholder="https://…/s/abcd1234"
              className={inputCls}
            />
          </div>

          <div className="mt-4">
            <label className="mb-1.5 block font-fredoka text-sm font-semibold text-foreground">
              Additional details (optional)
            </label>
            <textarea
              data-testid="dmca-description"
              value={form.description}
              onChange={set("description")}
              rows={3}
              maxLength={5000}
              className={`${inputCls} resize-y leading-relaxed`}
            />
          </div>

          <div className="mt-6 flex flex-col gap-3">
            <label className="flex cursor-pointer items-start gap-3 font-nunito text-sm text-foreground">
              <input
                data-testid="dmca-goodfaith"
                type="checkbox"
                checked={form.good_faith}
                onChange={set("good_faith")}
                className="mt-1 h-4 w-4 shrink-0 accent-[hsl(var(--primary))]"
              />
              <span>
                I have a good-faith belief that the use of the material described above is not
                authorized by the copyright owner, its agent, or the law.
              </span>
            </label>
            <label className="flex cursor-pointer items-start gap-3 font-nunito text-sm text-foreground">
              <input
                data-testid="dmca-accuracy"
                type="checkbox"
                checked={form.accuracy}
                onChange={set("accuracy")}
                className="mt-1 h-4 w-4 shrink-0 accent-[hsl(var(--primary))]"
              />
              <span>
                The information in this notice is accurate, and under penalty of perjury, I am the
                copyright owner or authorized to act on the owner's behalf.
              </span>
            </label>
          </div>

          <div className="mt-4">
            <label className="mb-1.5 block font-fredoka text-sm font-semibold text-foreground">
              Electronic signature (type your full name)
            </label>
            <input
              data-testid="dmca-signature"
              value={form.signature}
              onChange={set("signature")}
              required
              maxLength={200}
              className={inputCls}
            />
          </div>

          <button
            data-testid="dmca-submit"
            type="submit"
            disabled={!valid || submitting}
            className="btn-primary-cozy mt-6 flex items-center gap-2 px-6 py-3 text-base disabled:opacity-50"
          >
            {submitting ? <Loader2 className="h-4 w-4 animate-spin" /> : <ShieldCheck className="h-4 w-4" />}
            Submit takedown request
          </button>
        </form>
      )}
    </div>
  );
}
