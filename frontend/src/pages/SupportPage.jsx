import { useEffect, useState } from "react";
import { toast } from "sonner";
import {
  LifeBuoy, ShieldAlert, MessageSquare, Bug, Sparkles, CheckCircle2, Loader2, ChevronRight, Megaphone, Gem, Compass,
} from "lucide-react";
import { useLocation, useNavigate } from "react-router-dom";
import api from "@/lib/api";
import { ResponsiveModal } from "@/components/ResponsiveModal";
import { collectBugContext } from "@/lib/bugContext";
import PageHeader from "@/components/PageHeader";
import RarityLadder from "@/components/RarityLadder";
import { replayTour } from "@/lib/tours";

const SUPPORT_EMAIL = "info@artgarage.app";

const CATEGORIES = [
  { value: "feature", label: "Feature request" },
  { value: "question", label: "General question" },
  { value: "other", label: "Other" },
];

const EMPTY_CONTACT = { name: "", email: "", category: "question", subject: "", message: "" };
const EMPTY_BUG = { name: "", email: "", summary: "", steps: "", where: "", environment: "" };
const EMPTY_DMCA = {
  name: "", email: "", copyrighted_work: "", infringing_url: "",
  description: "", good_faith: false, accuracy: false, signature: "",
};

const inputCls =
  "w-full rounded-xl border-2 border-border bg-card p-3 font-nunito text-sm text-foreground outline-none transition-colors focus:border-primary";
const labelCls = "mb-1.5 block font-fredoka text-sm font-semibold text-foreground";

function Field({ label, children }) {
  return (
    <div>
      <label className={labelCls}>{label}</label>
      {children}
    </div>
  );
}

function SuccessPanel({ testid, refId, title, body, onAnother, anotherTestid, refTestid }) {
  return (
    <div data-testid={testid} className="rounded-2xl border-2 border-b-4 border-primary bg-primary/10 p-6">
      <div className="flex items-center gap-3">
        <CheckCircle2 className="h-6 w-6 text-primary" />
        <h3 className="font-fredoka text-xl font-bold text-foreground">{title}</h3>
      </div>
      <p className="mt-2 font-nunito text-sm text-muted-foreground">
        {body} Your reference ID is{" "}
        <span data-testid={refTestid} className="font-mono font-semibold text-foreground">{refId}</span>.
      </p>
      <button data-testid={anotherTestid} onClick={onAnother} className="btn-ghost-cozy mt-5 px-5 py-2.5 text-sm">
        Submit another
      </button>
    </div>
  );
}

function ActionCard({ Icon, title, desc, onClick, testid }) {
  return (
    <button
      type="button"
      data-testid={testid}
      onClick={onClick}
      className="group flex w-full items-center gap-4 rounded-2xl border-2 border-b-4 border-border bg-card p-5 text-left transition-all hover:-translate-y-0.5 hover:border-primary"
    >
      <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-primary/15 text-primary">
        <Icon className="h-6 w-6" />
      </span>
      <span className="min-w-0 flex-1">
        <span className="block font-fredoka text-lg font-bold text-foreground">{title}</span>
        <span className="block font-nunito text-sm text-muted-foreground">{desc}</span>
      </span>
      <ChevronRight className="h-5 w-5 shrink-0 text-muted-foreground transition-transform group-hover:translate-x-1 group-hover:text-primary" />
    </button>
  );
}

// One key per filled-in form: a retry after a lost response is recognised, not filed twice.
// Keyed by the exact content: editing the form makes it a new submission.
const _retryKeys = {};
const _newKey = () => crypto.randomUUID?.() || `${Date.now()}-${Math.random()}`;
const retryKey = (form, payload) => {
  const sig = JSON.stringify(payload);
  if (_retryKeys[form]?.sig !== sig) _retryKeys[form] = { sig, key: _newKey() };
  return _retryKeys[form].key;
};
const clearRetryKey = (form) => { delete _retryKeys[form]; };

export default function SupportPage() {
  const [openModal, setOpenModal] = useState(null); // 'contact' | 'bug' | 'dmca' | null
  const navigate = useNavigate();
  const { hash } = useLocation();
  useEffect(() => {
    if (hash) document.getElementById(hash.slice(1))?.scrollIntoView({ behavior: "smooth", block: "start" });
  }, [hash]);

  const [contact, setContact] = useState(EMPTY_CONTACT);
  const [contactBusy, setContactBusy] = useState(false);
  const [contactRef, setContactRef] = useState(null);

  const [bug, setBug] = useState(EMPTY_BUG);
  const [bugBusy, setBugBusy] = useState(false);
  const [bugRef, setBugRef] = useState(null);

  const [dmca, setDmca] = useState(EMPTY_DMCA);
  const [dmcaBusy, setDmcaBusy] = useState(false);
  const [dmcaRef, setDmcaRef] = useState(null);

  const setC = (k) => (e) => setContact((f) => ({ ...f, [k]: e.target.value }));
  const setB = (k) => (e) => setBug((f) => ({ ...f, [k]: e.target.value }));
  const setD = (k) => (e) =>
    setDmca((f) => ({ ...f, [k]: e.target.type === "checkbox" ? e.target.checked : e.target.value }));

  // ---- Contact ----
  const contactValid =
    contact.name.trim() && contact.email.trim() && contact.subject.trim() && contact.message.trim();
  const submitContact = async (e) => {
    e.preventDefault();
    if (!contactValid || contactBusy) return;
    setContactBusy(true);
    try {
      const { data } = await api.post("/support/contact", { ...contact, request_id: retryKey("contact", contact) });
      setContactRef(data.reference_id);
      setContact(EMPTY_CONTACT);
      clearRetryKey("contact");
    } catch (err) {
      const detail = err.response?.data?.detail;
      toast.error(typeof detail === "string" ? detail : "Couldn't send your message. Please try again.");
    } finally {
      setContactBusy(false);
    }
  };

  // ---- Bug ----
  const bugValid = bug.name.trim() && bug.email.trim() && bug.summary.trim() && bug.steps.trim();
  const submitBug = async (e) => {
    e.preventDefault();
    if (!bugValid || bugBusy) return;
    setBugBusy(true);
    try {
      const { data } = await api.post("/support/bug", { ...bug, context: collectBugContext(), request_id: retryKey("bug", bug) });
      setBugRef(data.reference_id);
      setBug(EMPTY_BUG);
      clearRetryKey("bug");
    } catch (err) {
      const detail = err.response?.data?.detail;
      toast.error(typeof detail === "string" ? detail : "Couldn't submit your bug report. Please try again.");
    } finally {
      setBugBusy(false);
    }
  };

  // ---- DMCA ----
  const dmcaValid =
    dmca.name.trim() && dmca.email.trim() && dmca.copyrighted_work.trim() &&
    dmca.infringing_url.trim() && dmca.signature.trim() && dmca.good_faith && dmca.accuracy;
  const submitDmca = async (e) => {
    e.preventDefault();
    if (!dmcaValid || dmcaBusy) return;
    setDmcaBusy(true);
    try {
      const { data } = await api.post("/support/dmca", { ...dmca, request_id: retryKey("dmca", dmca) });
      setDmcaRef(data.reference_id);
      setDmca(EMPTY_DMCA);
      clearRetryKey("dmca");
    } catch (err) {
      const detail = err.response?.data?.detail;
      toast.error(typeof detail === "string" ? detail : "Couldn't submit your request. Please try again.");
    } finally {
      setDmcaBusy(false);
    }
  };

  const mailto = (email, testid) => (
    <a
      data-testid={testid}
      href={`mailto:${email}`}
      className="font-semibold text-primary underline-offset-2 hover:underline"
    >
      {email}
    </a>
  );

  return (
    <div data-testid="support-page" className="mx-auto max-w-2xl">
      <PageHeader
        icon={LifeBuoy}
        title="Support"
        subtitle="Questions, bugs, or copyright — reach us here."
        testid="support-header"
      />
      <p className="-mt-4 mb-8 font-nunito text-sm text-muted-foreground">
        Prefer email? Reach us any time at {mailto(SUPPORT_EMAIL, "support-contact-email")}.
      </p>

      {/* Action buttons */}
      <div className="mb-10 grid gap-3">
        <ActionCard
          testid="open-whats-new-btn"
          Icon={Megaphone}
          title="What's New"
          desc="See the latest features, improvements and fixes."
          onClick={() => navigate("/whats-new")}
        />
        <ActionCard
          testid="replay-tour-btn"
          Icon={Compass}
          title="Replay welcome tour"
          desc="A quick refresher on scanning, artwork, rarity and privacy."
          onClick={() => replayTour()}
        />
        <ActionCard
          testid="open-contact-btn"
          Icon={MessageSquare}
          title="Get in touch"
          desc="Ask a question, request a feature, or just say hi."
          onClick={() => setOpenModal("contact")}
        />
        <ActionCard
          testid="open-bug-btn"
          Icon={Bug}
          title="Report a bug"
          desc="Something broken? Tell our dev team exactly what happened."
          onClick={() => setOpenModal("bug")}
        />
        <ActionCard
          testid="open-dmca-btn"
          Icon={ShieldAlert}
          title="DMCA takedown request"
          desc="Rights holders can request removal of infringing content."
          onClick={() => setOpenModal("dmca")}
        />
      </div>

      {/* Rarity guide */}
      <section
        id="rarity"
        data-testid="support-rarity-guide"
        className="mb-4 scroll-mt-24 rounded-2xl border-2 border-b-4 border-border bg-card p-5"
      >
        <div className="flex items-start gap-3">
          <span className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-primary/15 text-primary">
            <Gem className="h-5 w-5" />
          </span>
          <div>
            <h2 className="font-fredoka text-lg font-semibold text-foreground">How rarity works</h2>
            <p className="mt-1 font-nunito text-sm leading-relaxed text-muted-foreground">
              When a vehicle is identified, AI scores how rare and collectible it is in the real world, from 0 to
              100 — weighing how many were made, limited editions, enthusiast appeal and collector value. It's
              about the vehicle itself, not how often it's spotted in Art Garage. Tap any rarity pill to see a
              vehicle's score and the reason behind it.
            </p>
          </div>
        </div>
        <div className="mt-4">
          <RarityLadder testid="support-rarity-ladder" />
        </div>
        <p className="mt-3 font-nunito text-xs leading-relaxed text-muted-foreground">
          Bonus XP is added for each vehicle in your garage. Toys are rated on the toy itself (chase pieces and limited runs score higher) and earn half the bonus. Toy and fictional rarities have their own badges and don't count toward the real-vehicle rarity badges.
        </p>
      </section>

      {/* Fan-art positioning */}
      <div
        data-testid="support-fanart-note"
        className="mb-4 flex items-start gap-3 rounded-2xl border-2 border-b-4 border-secondary/40 bg-secondary/5 p-5"
      >
        <span className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-secondary/15 text-secondary">
          <Sparkles className="h-5 w-5" />
        </span>
        <div>
          <h2 className="font-fredoka text-lg font-semibold text-foreground">About Art Garage artworks</h2>
          <p className="mt-1 font-nunito text-sm leading-relaxed text-muted-foreground">
            The artworks Art Garage creates are original, hand-styled artwork interpretations —
            personal, transformative fan art made for your own collection. They are not official
            merchandise and are not affiliated with, endorsed by, or sponsored by any vehicle
            manufacturer or brand. Brand names are used only to describe a vehicle.
          </p>
        </div>
      </div>

      <p className="font-nunito text-sm text-muted-foreground">
        Prefer email? Reach us any time at {mailto(SUPPORT_EMAIL, "contact-email-link")} for general
        questions, bug reports, or copyright notices.
      </p>

      {/* ---------- Contact modal ---------- */}
      <ResponsiveModal
        open={openModal === "contact"}
        onOpenChange={(v) => setOpenModal(v ? "contact" : null)}
        title="Get in touch"
        description="Every message is read. We'll reply to the email you provide if needed."
        testid="contact-modal"
      >
        {contactRef ? (
          <SuccessPanel
            testid="contact-success"
            refTestid="contact-reference"
            anotherTestid="contact-another-btn"
            refId={contactRef}
            title="Message sent"
            body="Thanks for reaching out!"
            onAnother={() => setContactRef(null)}
          />
        ) : (
          <form data-testid="contact-form" onSubmit={submitContact} className="grid gap-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <Field label="Your name">
                <input data-testid="contact-name" value={contact.name} onChange={setC("name")} required maxLength={200} className={inputCls} />
              </Field>
              <Field label="Your email">
                <input data-testid="contact-email" type="email" value={contact.email} onChange={setC("email")} required maxLength={200} className={inputCls} />
              </Field>
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <Field label="Category">
                <select data-testid="contact-category" value={contact.category} onChange={setC("category")} className={inputCls}>
                  {CATEGORIES.map((c) => (
                    <option key={c.value} value={c.value}>{c.label}</option>
                  ))}
                </select>
              </Field>
              <Field label="Subject">
                <input data-testid="contact-subject" value={contact.subject} onChange={setC("subject")} required maxLength={200} className={inputCls} />
              </Field>
            </div>
            <Field label="Message">
              <textarea
                data-testid="contact-message" value={contact.message} onChange={setC("message")}
                required rows={5} maxLength={5000}
                placeholder="Tell us what's on your mind — your feature idea or a question."
                className={`${inputCls} resize-y leading-relaxed`}
              />
            </Field>
            <button
              data-testid="contact-submit" type="submit" disabled={!contactValid || contactBusy}
              className="btn-primary-cozy mt-1 flex items-center justify-center gap-2 px-6 py-3 text-base disabled:opacity-50"
            >
              {contactBusy ? <Loader2 className="h-4 w-4 animate-spin" /> : <MessageSquare className="h-4 w-4" />}
              Send message
            </button>
          </form>
        )}
      </ResponsiveModal>

      {/* ---------- Bug modal ---------- */}
      <ResponsiveModal
        open={openModal === "bug"}
        onOpenChange={(v) => setOpenModal(v ? "bug" : null)}
        title="Report a bug"
        description="Goes straight to our team at info@artgarage.app."
        testid="bug-modal"
      >
        {bugRef ? (
          <SuccessPanel
            testid="bug-success"
            refTestid="bug-reference"
            anotherTestid="bug-another-btn"
            refId={bugRef}
            title="Bug reported"
            body="Thanks — our dev team has your report."
            onAnother={() => setBugRef(null)}
          />
        ) : (
          <form data-testid="bug-form" onSubmit={submitBug} className="grid gap-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <Field label="Your name">
                <input data-testid="bug-name" value={bug.name} onChange={setB("name")} required maxLength={200} className={inputCls} />
              </Field>
              <Field label="Your email">
                <input data-testid="bug-email" type="email" value={bug.email} onChange={setB("email")} required maxLength={200} className={inputCls} />
              </Field>
            </div>
            <Field label="Short summary">
              <input
                data-testid="bug-summary" value={bug.summary} onChange={setB("summary")} required maxLength={200}
                placeholder="e.g. Artwork doesn't download on iPhone"
                className={inputCls}
              />
            </Field>
            <Field label="What happened / steps to reproduce">
              <textarea
                data-testid="bug-steps" value={bug.steps} onChange={setB("steps")} required rows={5} maxLength={5000}
                placeholder="1. Spotted a ride  2. Tapped Download Artwork  3. Nothing happened…"
                className={`${inputCls} resize-y leading-relaxed`}
              />
            </Field>
            <Field label="Where it happened — page or URL (optional)">
              <input
                data-testid="bug-where" value={bug.where} onChange={setB("where")} maxLength={1000}
                placeholder="/garage, or a link to the page"
                className={inputCls}
              />
            </Field>
            <Field label="Browser / device (optional)">
              <input
                data-testid="bug-environment" value={bug.environment} onChange={setB("environment")} maxLength={300}
                placeholder="e.g. Safari on iPhone 14, Chrome on Windows"
                className={inputCls}
              />
            </Field>
            <button
              data-testid="bug-submit" type="submit" disabled={!bugValid || bugBusy}
              className="btn-primary-cozy mt-1 flex items-center justify-center gap-2 px-6 py-3 text-base disabled:opacity-50"
            >
              {bugBusy ? <Loader2 className="h-4 w-4 animate-spin" /> : <Bug className="h-4 w-4" />}
              Submit bug report
            </button>
          </form>
        )}
      </ResponsiveModal>

      {/* ---------- DMCA modal ---------- */}
      <ResponsiveModal
        open={openModal === "dmca"}
        onOpenChange={(v) => setOpenModal(v ? "dmca" : null)}
        title="DMCA takedown request"
        description="For rights holders (or their authorized agents) only. We review every request."
        testid="dmca-modal"
      >
        {dmcaRef ? (
          <SuccessPanel
            testid="dmca-success"
            refTestid="dmca-reference"
            anotherTestid="dmca-another-btn"
            refId={dmcaRef}
            title="Request received"
            body="Thank you — your takedown request has been logged and our team has been notified."
            onAnother={() => setDmcaRef(null)}
          />
        ) : (
          <form data-testid="dmca-form" onSubmit={submitDmca} className="grid gap-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <Field label="Your full name">
                <input data-testid="dmca-name" value={dmca.name} onChange={setD("name")} required maxLength={200} className={inputCls} />
              </Field>
              <Field label="Your email">
                <input data-testid="dmca-email" type="email" value={dmca.email} onChange={setD("email")} required maxLength={200} className={inputCls} />
              </Field>
            </div>
            <Field label="Describe the copyrighted work you own">
              <textarea
                data-testid="dmca-work" value={dmca.copyrighted_work} onChange={setD("copyrighted_work")}
                required rows={3} maxLength={3000}
                placeholder="e.g. My original photograph of a 1967 Mustang, first published at…"
                className={`${inputCls} resize-y leading-relaxed`}
              />
            </Field>
            <Field label="Link to the infringing content on Art Garage">
              <input
                data-testid="dmca-url" value={dmca.infringing_url} onChange={setD("infringing_url")}
                required maxLength={1000} placeholder="https://…/s/abcd1234" className={inputCls}
              />
            </Field>
            <Field label="Additional details (optional)">
              <textarea data-testid="dmca-description" value={dmca.description} onChange={setD("description")} rows={3} maxLength={5000} className={`${inputCls} resize-y leading-relaxed`} />
            </Field>
            <div className="flex flex-col gap-3">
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
            <Field label="Electronic signature (type your full name)">
              <input data-testid="dmca-signature" value={dmca.signature} onChange={setD("signature")} required maxLength={200} className={inputCls} />
            </Field>
            <button
              data-testid="dmca-submit" type="submit" disabled={!dmcaValid || dmcaBusy}
              className="btn-primary-cozy mt-1 flex items-center justify-center gap-2 px-6 py-3 text-base disabled:opacity-50"
            >
              {dmcaBusy ? <Loader2 className="h-4 w-4 animate-spin" /> : <ShieldAlert className="h-4 w-4" />}
              Submit takedown request
            </button>
          </form>
        )}
      </ResponsiveModal>
    </div>
  );
}
