import { useEffect, useState } from "react";
import { SectionHeading } from "@/components/SectionHeading";
import { useNavigate } from "react-router-dom";
import { Megaphone, TrendingUp, Wrench, Rocket, Loader2, ArrowLeft } from "lucide-react";
import api from "@/lib/api";
import PageHeader from "@/components/PageHeader";
import { useAuth } from "@/context/AuthContext";

export const KIND_META = {
  new: { label: "New", Icon: Rocket, cls: "bg-primary/15 text-primary border-primary/40" },
  improved: { label: "Improved", Icon: TrendingUp, cls: "bg-accent/15 text-accent border-accent/40" },
  fixed: { label: "Fixed", Icon: Wrench, cls: "bg-muted text-muted-foreground border-border" },
};

const fmt = (iso) => (iso ? new Date(iso).toLocaleDateString(undefined, { year: "numeric", month: "long", day: "numeric" }) : "");

export const NoteCard = ({ note, testid }) => (
  <article data-testid={testid} className="card-cozy p-6">
    <p className="font-data text-body text-muted-foreground">
      {note.version ? `Version ${note.version} · ` : ""}{fmt(note.published_at) || "Draft"}
    </p>
    <SectionHeading as="h2" kicker="whats-new" className="mt-1">{note.title}</SectionHeading>
    {note.summary && <p className="mt-2 font-nunito text-body text-muted-foreground">{note.summary}</p>}
    {note.items?.length > 0 && (
      <ul className="mt-4 space-y-2">
        {note.items.map((it, i) => {
          const m = KIND_META[it.kind] || KIND_META.improved;
          return (
            <li key={i} className="flex items-start gap-3 font-nunito text-body text-foreground">
              <span className={`mt-0.5 inline-flex shrink-0 items-center gap-1 rounded-full border px-2 py-0.5 font-fredoka text-fine font-bold uppercase ${m.cls}`}>
                <m.Icon className="h-3 w-3" /> {m.label}
              </span>
              <span>{it.text}</span>
            </li>
          );
        })}
      </ul>
    )}
  </article>
);

export default function WhatsNewPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [notes, setNotes] = useState(null);
  useEffect(() => {
    api.get("/whats-new").then(({ data }) => setNotes(data)).catch(() => setNotes([]));
    if (user?.user_id && !user.is_guest) api.post("/whats-new/seen").catch(() => {});
  }, [user?.user_id, user?.is_guest]);
  return (
    <div data-testid="whats-new-page" className="mx-auto max-w-2xl">
      <button
        type="button"
        data-testid="whats-new-back"
        // React Router's history idx is 0 when this page is the first in-app entry (e.g. a direct link).
        onClick={() => (window.history.state?.idx > 0 ? navigate(-1) : navigate("/", { replace: true }))}
        className="mb-4 inline-flex items-center gap-1.5 font-fredoka text-body font-semibold text-muted-foreground hover:text-foreground"
      >
        <ArrowLeft className="icon-md" /> Back
      </button>
      <PageHeader icon={Megaphone} title="What's New" subtitle="The latest updates and improvements to Art Garage." testid="whats-new-header" />
      {notes === null ? (
        <Loader2 className="mx-auto icon-md animate-spin text-muted-foreground" />
      ) : notes.length === 0 ? (
        <p data-testid="whats-new-empty" className="font-nunito text-body text-muted-foreground">No updates posted yet — check back soon.</p>
      ) : (
        <div className="space-y-5">
          {notes.map((n) => <NoteCard key={n.id} note={n} testid={`whats-new-note-${n.id}`} />)}
        </div>
      )}
    </div>
  );
}
