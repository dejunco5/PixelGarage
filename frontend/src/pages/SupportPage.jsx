import { useState } from "react";
import { toast } from "sonner";
import { LifeBuoy, ShieldCheck, MessageSquare, Sparkles, CheckCircle2, Loader2 } from "lucide-react";
import api from "@/lib/api";

const CONTACT_EMAIL = "info@pixelgarage.net";
const DMCA_EMAIL = "dmca@pixelgarage.net";

const CATEGORIES = [
  { value: "bug", label: "Bug report" },
  { value: "feature", label: "Feature request" },
  { value: "question", label: "General question" },
  { value: "other", label: "Other" },
];

const EMPTY_CONTACT = { name: "", email: "", category: "bug", subject: "", message: "" };
const EMPTY_DMCA = {
  name: "",
  email: "",
  copyrighted_work: "",
  infringing_url: "",
  description: "",
  good_faith: false,
  accuracy: false,
  signature: "",
};

const inputCls =
  "w-full rounded-xl border-2 border-border bg-card p-3 font-nunito text-sm text-foreground outline-none transition-colors focus:border-primary";

export default function SupportPage() {
  const [contact, setContact] = useState(EMPTY_CONTACT);
  const [contactBusy, setContactBusy] = useState(false);
  const [contactRef, setContactRef] = useState(null);

  const [dmca, setDmca] = useState(EMPTY_DMCA);
  const [dmcaBusy, setDmcaBusy] = useState(false);
  const [dmcaRef, setDmcaRef] = useState(null);

  const setC = (k) => (e) => setContact((f) => ({ ...f, [k]: e.target.value }));
  const setD = (k) => (e) =>
    setDmca((f) => ({ ...f, [k]: e.target.type === "checkbox" ? e.target.checked : e.target.value }));

  const contactValid =
    contact.name.trim() && contact.email.trim() && contact.subject.trim() && contact.message.trim();

  const submitContact = async (e) => {
    e.preventDefault();
    if (!contactValid || contactBusy) return;
    setContactBusy(true);
    try {
      const { data } = await api.post("/support/contact", contact);
      setContactRef(data.reference_id);
      toast.success("Thanks! Your message was sent.");
      setContact(EMPTY_CONTACT);
    } catch (err) {
      const detail = err.response?.data?.detail;
      toast.error(typeof detail === "string" ? detail : "Could not send your message. Please try again.");
    } finally {
      setContactBusy(false);
    }
  };

  const dmcaValid =
    dmca.name.trim() &&
    dmca.email.trim() &&
    dmca.copyrighted_work.trim() &&
    dmca.infringing_url.trim() &&
    dmca.signature.trim() &&
    dmca.good_faith &&
    dmca.accuracy;

  const submitDmca = async (e) => {
    e.preventDefault();
    if (!dmcaValid || dmcaBusy) return;
    setDmcaBusy(true);
    try {
      const { data } = await api.post("/support/dmca", dmca);
      setDmcaRef(data.reference_id);
      toast.success("Your takedown request was received.");
      setDmca(EMPTY_DMCA);
    } catch (err) {
      const detail = err.response?.data?.detail;
      toast.error(typeof detail === "string" ? detail : "Could not submit your request. Please try again.");
    } finally {
      setDmcaBusy(false);
    }
  };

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
        We'd love to hear from you. Report a bug, request a feature, or ask a question using the
        form below — or email us any time at{" "}
        <a
          data-testid="support-contact-email"
          href={`mailto:${CONTACT_EMAIL}`}
          className="font-semibold text-primary underline-offset-2 hover:underline"
        >
          {CONTACT_EMAIL}
        </a>
        .
      </p>

      {/* ---------- General contact ---------- */}
      <div className="mb-3 flex items-center gap-2">
        <MessageSquare className="h-5 w-5 text-primary" />
        <h2 className="font-fredoka text-2xl font-bold text-foreground">Get in touch</h2>
      </div>
      <p className="mb-6 max-w-2xl font-nunito text-sm text-muted-foreground">
        Found something broken? Have an idea that would make PixelGarage better? Tell us — every
        message is read. You can also email us directly at{" "}
        <a
          data-testid="contact-email-link"
          href={`mailto:${CONTACT_EMAIL}`}
          className="font-semibold text-primary underline-offset-2 hover:underline"
        >
          {CONTACT_EMAIL}
        </a>
        .
      </p>

      {contactRef ? (
        <div
          data-testid="contact-success"
          className="mb-14 max-w-2xl rounded-2xl border-2 border-b-4 border-primary bg-primary/10 p-6"
        >
          <div className="flex items-center gap-3">
            <CheckCircle2 className="h-6 w-6 text-primary" />
            <h3 className="font-fredoka text-xl font-bold text-foreground">Message sent</h3>
          </div>
          <p className="mt-2 font-nunito text-sm text-muted-foreground">
            Thanks for reaching out! Your reference ID is{" "}
            <span data-testid="contact-reference" className="font-mono font-semibold text-foreground">
              {contactRef}
            </span>
            . We'll reply to the email you provided if a response is needed.
          </p>
          <button
            data-testid="contact-another-btn"
            onClick={() => setContactRef(null)}
            className="btn-ghost-cozy mt-5 px-5 py-2.5 text-sm"
          >
            Send another message
          </button>
        </div>
      ) : (
        <form data-testid="contact-form" onSubmit={submitContact} className="mb-14 max-w-2xl">
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1.5 block font-fredoka text-sm font-semibold text-foreground">
                Your name
              </label>
              <input data-testid="contact-name" value={contact.name} onChange={setC("name")} required maxLength={200} className={inputCls} />
            </div>
            <div>
              <label className="mb-1.5 block font-fredoka text-sm font-semibold text-foreground">
                Your email
              </label>
              <input data-testid="contact-email" type="email" value={contact.email} onChange={setC("email")} required maxLength={200} className={inputCls} />
            </div>
          </div>
          <div className="mt-4 grid gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1.5 block font-fredoka text-sm font-semibold text-foreground">
                Category
              </label>
              <select data-testid="contact-category" value={contact.category} onChange={setC("category")} className={inputCls}>
                {CATEGORIES.map((c) => (
                  <option key={c.value} value={c.value}>
                    {c.label}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1.5 block font-fredoka text-sm font-semibold text-foreground">
                Subject
              </label>
              <input data-testid="contact-subject" value={contact.subject} onChange={setC("subject")} required maxLength={200} className={inputCls} />
            </div>
          </div>
          <div className="mt-4">
            <label className="mb-1.5 block font-fredoka text-sm font-semibold text-foreground">
              Message
            </label>
            <textarea
              data-testid="contact-message"
              value={contact.message}
              onChange={setC("message")}
              required
              rows={5}
              maxLength={5000}
              placeholder="Tell us what's on your mind — steps to reproduce a bug, your feature idea, or a question."
              className={`${inputCls} resize-y leading-relaxed`}
            />
          </div>
          <button
            data-testid="contact-submit"
            type="submit"
            disabled={!contactValid || contactBusy}
            className="btn-primary-cozy mt-6 flex items-center gap-2 px-6 py-3 text-base disabled:opacity-50"
          >
            {contactBusy ? <Loader2 className="h-4 w-4 animate-spin" /> : <MessageSquare className="h-4 w-4" />}
            Send message
          </button>
        </form>
      )}

      <div className="my-10 border-t-2 border-dashed border-border" />

      {/* ---------- Fan-art positioning ---------- */}
      <div
        data-testid="support-fanart-note"
        className="mb-8 flex items-start gap-3 rounded-2xl border-2 border-b-4 border-secondary/40 bg-secondary/5 p-5"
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

      {/* ---------- DMCA ---------- */}
      <div className="mb-3 flex items-center gap-2">
        <ShieldCheck className="h-5 w-5 text-primary" />
        <h2 className="font-fredoka text-2xl font-bold text-foreground">DMCA takedown request</h2>
      </div>
      <p className="mb-6 max-w-2xl font-nunito text-sm text-muted-foreground">
        If you are the rights holder (or authorized to act on their behalf) and believe your
        copyrighted work has been used without authorization, submit this form. We review every
        request and respond promptly. You can also email your notice directly to{" "}
        <a
          data-testid="dmca-email-link"
          href={`mailto:${DMCA_EMAIL}`}
          className="font-semibold text-primary underline-offset-2 hover:underline"
        >
          {DMCA_EMAIL}
        </a>
        .
      </p>

      {dmcaRef ? (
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
              {dmcaRef}
            </span>
            . We'll follow up at the email you provided.
          </p>
          <button
            data-testid="dmca-another-btn"
            onClick={() => setDmcaRef(null)}
            className="btn-ghost-cozy mt-5 px-5 py-2.5 text-sm"
          >
            Submit another request
          </button>
        </div>
      ) : (
        <form data-testid="dmca-form" onSubmit={submitDmca} className="max-w-2xl">
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1.5 block font-fredoka text-sm font-semibold text-foreground">
                Your full name
              </label>
              <input data-testid="dmca-name" value={dmca.name} onChange={setD("name")} required maxLength={200} className={inputCls} />
            </div>
            <div>
              <label className="mb-1.5 block font-fredoka text-sm font-semibold text-foreground">
                Your email
              </label>
              <input data-testid="dmca-email" type="email" value={dmca.email} onChange={setD("email")} required maxLength={200} className={inputCls} />
            </div>
          </div>

          <div className="mt-4">
            <label className="mb-1.5 block font-fredoka text-sm font-semibold text-foreground">
              Describe the copyrighted work you own
            </label>
            <textarea
              data-testid="dmca-work"
              value={dmca.copyrighted_work}
              onChange={setD("copyrighted_work")}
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
              value={dmca.infringing_url}
              onChange={setD("infringing_url")}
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
            <textarea data-testid="dmca-description" value={dmca.description} onChange={setD("description")} rows={3} maxLength={5000} className={`${inputCls} resize-y leading-relaxed`} />
          </div>

          <div className="mt-6 flex flex-col gap-3">
            <label className="flex cursor-pointer items-start gap-3 font-nunito text-sm text-foreground">
              <input data-testid="dmca-goodfaith" type="checkbox" checked={dmca.good_faith} onChange={setD("good_faith")} className="mt-1 h-4 w-4 shrink-0 accent-[hsl(var(--primary))]" />
              <span>
                I have a good-faith belief that the use of the material described above is not
                authorized by the copyright owner, its agent, or the law.
              </span>
            </label>
            <label className="flex cursor-pointer items-start gap-3 font-nunito text-sm text-foreground">
              <input data-testid="dmca-accuracy" type="checkbox" checked={dmca.accuracy} onChange={setD("accuracy")} className="mt-1 h-4 w-4 shrink-0 accent-[hsl(var(--primary))]" />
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
            <input data-testid="dmca-signature" value={dmca.signature} onChange={setD("signature")} required maxLength={200} className={inputCls} />
          </div>

          <button
            data-testid="dmca-submit"
            type="submit"
            disabled={!dmcaValid || dmcaBusy}
            className="btn-primary-cozy mt-6 flex items-center gap-2 px-6 py-3 text-base disabled:opacity-50"
          >
            {dmcaBusy ? <Loader2 className="h-4 w-4 animate-spin" /> : <ShieldCheck className="h-4 w-4" />}
            Submit takedown request
          </button>
        </form>
      )}
    </div>
  );
}
