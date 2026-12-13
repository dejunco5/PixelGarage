import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { toast } from "sonner";
import { MessageCircle, Heart, Loader2, MoreHorizontal, Pencil, Trash2, Flag, Ban, Megaphone, User, Pin } from "lucide-react";
import api, { mediaUrl, formatApiError, moderationReject } from "@/lib/api";
import { FRAME_CLASS } from "@/lib/frames";
import { announceBadges } from "@/lib/badges";
import { useAuth } from "@/context/AuthContext";
import { useConfirm } from "@/context/ConfirmContext";
import { useSignupPrompt } from "@/context/SignupPromptContext";
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from "@/components/ui/dropdown-menu";
import ReportDialog from "@/components/ReportDialog";
import RelativeDate from "@/components/RelativeDate";
import { FieldError } from "@/components/FieldError";

const MAX = 500;
const PREVIEW = 3;

// Text with @mentions highlighted and linked to profiles.
function CommentText({ text, mentions }) {
  const names = (mentions || []).filter((m) => m.name);
  if (!names.length) return <>{text}</>;
  const esc = names.map((m) => m.name.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).sort((a, b) => b.length - a.length);
  const parts = text.split(new RegExp(`(@(?:${esc.join("|")}))`, "g"));
  return parts.map((p, i) => {
    const m = p.startsWith("@") && names.find((n) => `@${n.name}` === p);
    return m ? <Link key={i} to={`/u/${m.user_id}`} className="font-semibold text-primary hover:underline">{p}</Link> : <span key={i}>{p}</span>;
  });
}

function Avatar({ c }) {
  return c.user_picture ? (
    <img src={mediaUrl(c.user_picture)} alt="" className={`h-8 w-8 shrink-0 rounded-full object-cover ${FRAME_CLASS[c.user_avatar_frame] || ""}`} />
  ) : (
    <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-primary/15 text-primary"><User className="h-4 w-4" /></span>
  );
}

// Text box with @mention suggestions (owner, people in the thread, people you follow).
function Composer({ targetType, targetId, initial = "", initialMentions = [], canHostUpdate, onSubmit, onCancel, submitLabel = "Post", testid }) {
  const [text, setText] = useState(initial);
  const [mentions, setMentions] = useState(initialMentions);
  const [hostUpdate, setHostUpdate] = useState(false);
  const [sugs, setSugs] = useState([]);
  const [hi, setHi] = useState(0);
  const reqId = useRef(0);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const ref = useRef(null);
  const query = (() => {
    const pos = ref.current?.selectionStart ?? text.length;
    const m = /(^|\s)@([^\s@]{0,30})$/.exec(text.slice(0, pos));
    return m ? m[2] : null;
  })();
  useEffect(() => {
    if (query == null) return setSugs([]);
    const id = ++reqId.current;
    const t = setTimeout(() => {
      api.get("/comments/mention-suggestions", { params: { target_type: targetType, target_id: targetId, q: query } })
        .then(({ data }) => { if (id === reqId.current) { setSugs(data || []); setHi(0); } })
        .catch(() => { if (id === reqId.current) setSugs([]); });
    }, 200);
    return () => clearTimeout(t);
  }, [query, targetType, targetId]);
  const pick = (u) => {
    if (!mentions.some((x) => x.user_id === u.user_id) && mentions.filter((m) => text.includes(`@${m.name}`)).length >= 5) {
      setSugs([]);
      return toast.info("You can mention up to 5 people in one comment.");
    }
    const pos = ref.current?.selectionStart ?? text.length;
    const before = text.slice(0, pos).replace(/@([^\s@]{0,30})$/, `@${u.name} `);
    setText(before + text.slice(pos));
    setMentions((m) => (m.some((x) => x.user_id === u.user_id) ? m : [...m, { user_id: u.user_id, name: u.name }]));
    setSugs([]);
    ref.current?.focus();
  };
  const submit = async () => {
    if (!text.trim() || busy) return;
    setBusy(true);
    setErr("");
    try {
      const used = mentions.filter((m) => text.includes(`@${m.name}`));
      await onSubmit({ text: text.trim(), mentions: used.map((m) => m.user_id), host_update: hostUpdate });
      if (!initial) { setText(""); setMentions([]); setHostUpdate(false); }
    } catch (e) {
      const d = e.response?.data?.detail;
      const m = moderationReject(e);
      if (d?.code === "moderation_unavailable" || /unavailable/i.test(d?.message || "")) toast.error("Our safety check is unavailable right now — please try again in a few minutes.");
      else if (m) setErr(m.message);
      else toast.error(formatApiError(d ?? "Couldn't post. Please try again."));
    } finally {
      setBusy(false);
    }
  };
  return (
    <div className="relative" data-testid={testid}>
      <textarea ref={ref} value={text} maxLength={MAX} rows={2} data-testid={`${testid}-input`}
        onChange={(e) => { setText(e.target.value); setErr(""); }}
        onKeyDown={(e) => {
          if (!sugs.length) return;
          if (e.key === "ArrowDown") { e.preventDefault(); setHi((h) => (h + 1) % sugs.length); }
          else if (e.key === "ArrowUp") { e.preventDefault(); setHi((h) => (h - 1 + sugs.length) % sugs.length); }
          else if (e.key === "Enter" || e.key === "Tab") { e.preventDefault(); pick(sugs[hi] || sugs[0]); }
          else if (e.key === "Escape") { e.stopPropagation(); setSugs([]); }
        }}
        aria-autocomplete="list" aria-expanded={sugs.length > 0}
        placeholder="Add a comment… type @ to mention someone"
        className="w-full resize-y rounded-xl border-2 border-border bg-card p-3 font-nunito text-sm text-foreground outline-none transition-colors focus:border-primary" />
      {sugs.length > 0 && (
        <div data-testid={`${testid}-mentions`} className="absolute left-2 top-full z-20 mt-1 w-60 overflow-hidden rounded-xl border-2 border-border bg-card shadow-lg">
          {sugs.map((u, i) => (
            <button key={u.user_id} type="button" role="option" aria-selected={i === hi} onMouseDown={(e) => { e.preventDefault(); pick(u); }} onClick={() => pick(u)}
              className={`flex w-full items-center gap-2 px-3 py-2 text-left font-fredoka text-sm hover:bg-muted ${i === hi ? "bg-muted" : ""}`}>
              <Avatar c={{ user_picture: u.picture, user_avatar_frame: u.avatar_frame }} /> {u.name}
            </button>
          ))}
        </div>
      )}
      <FieldError testid={`${testid}-error`} message={err} appeal={{ field: "comment", text, context: "Comment" }} />
      <div className="mt-2 flex flex-wrap items-center justify-between gap-2">
        <span className="font-nunito text-xs text-muted-foreground">{text.length}/{MAX}</span>
        <div className="flex flex-wrap items-center gap-2">
          {canHostUpdate && (
            <label className="flex cursor-pointer items-center gap-1.5 font-nunito text-xs text-foreground" data-testid={`${testid}-host-update`}>
              <input type="checkbox" checked={hostUpdate} onChange={(e) => setHostUpdate(e.target.checked)} className="accent-[hsl(var(--primary))]" />
              <Megaphone className="h-3.5 w-3.5 text-primary" /> Post as host update
            </label>
          )}
          {onCancel && <button type="button" onClick={onCancel} className="btn-ghost-cozy px-3 py-1.5 text-xs">Cancel</button>}
          <button type="button" onClick={submit} disabled={!text.trim() || busy} data-testid={`${testid}-submit`}
            className="btn-primary-cozy flex items-center gap-1.5 px-4 py-1.5 text-sm disabled:opacity-50">
            {busy && <Loader2 className="h-3.5 w-3.5 animate-spin" />} {submitLabel}
          </button>
        </div>
      </div>
    </div>
  );
}

function CommentRow({ c, ownerLabel, targetType, targetId, isHost, onChanged, onReport }) {
  const { user } = useAuth();
  const confirm = useConfirm();
  const { promptSignup } = useSignupPrompt();
  const [editing, setEditing] = useState(false);
  const mine = user?.user_id === c.user_id;
  const heart = async () => {
    if (!user || user.is_guest) return promptSignup("Create a free account to heart comments.");
    try {
      const { data } = await api.post(`/comments/${c.id}/heart`);
      onChanged({ ...c, ...data });
    } catch { toast.error("Couldn't update. Please try again."); }
  };
  const remove = async () => {
    if (!(await confirm({ title: "Remove this comment?", description: "It will be removed for everyone.", confirmText: "Remove" }))) return;
    try { await api.delete(`/comments/${c.id}`); onChanged(null); } catch { toast.error("Couldn't remove it. Please try again."); }
  };
  const block = async () => {
    if (!(await confirm({ title: `Block ${c.user_name}?`, description: "You won't see their comments, and they can't comment on your posts. You can unblock them in Settings.", confirmText: "Block" }))) return;
    try { await api.post(`/users/${c.user_id}/block`); toast.success(`${c.user_name} blocked`); onChanged(null, c.user_id); } catch { toast.error("Couldn't block. Please try again."); }
  };
  const pin = async (pinned) => {
    try { await api.post(`/comments/${c.id}/pin`, null, { params: { pinned } }); onChanged("reload"); } catch { toast.error("Couldn't update. Please try again."); }
  };
  return (
    <li data-testid={`comment-${c.id}`} className={`flex gap-3 ${c.pinned ? "rounded-xl border-2 border-primary/40 bg-primary/5 p-3" : ""}`}>
      <Link to={`/u/${c.user_id}`} className="shrink-0"><Avatar c={c} /></Link>
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-x-2 gap-y-0.5">
          <Link to={`/u/${c.user_id}`} className="font-fredoka text-sm font-semibold text-foreground hover:underline">{c.user_name}</Link>
          {c.is_owner && <span className="rounded-full bg-primary/15 px-1.5 font-vt323 text-[11px] uppercase tracking-wider text-primary">{ownerLabel}</span>}
          {c.pinned && <span className="flex items-center gap-1 font-vt323 text-[11px] uppercase tracking-wider text-primary"><Megaphone className="h-3 w-3" /> Host update</span>}
          <RelativeDate iso={c.created_at} testid={`comment-date-${c.id}`} className="font-vt323 text-[12px] uppercase tracking-wider text-secondary" />
          {c.edited_at && <span className="font-nunito text-[11px] text-muted-foreground">edited</span>}
        </div>
        {editing ? (
          <div className="mt-1">
            <Composer targetType={targetType} targetId={targetId} initial={c.text} initialMentions={c.mentions || []} submitLabel="Save" testid={`comment-edit-${c.id}`}
              onCancel={() => setEditing(false)}
              onSubmit={async ({ text, mentions }) => { const { data } = await api.patch(`/comments/${c.id}`, { text, mentions }); onChanged(data); setEditing(false); }} />
          </div>
        ) : (
          <p className="mt-0.5 whitespace-pre-line break-words font-nunito text-sm text-foreground/90"><CommentText text={c.text} mentions={c.mentions} /></p>
        )}
        <div className="mt-1 flex items-center gap-1">
          <button type="button" onClick={mine ? undefined : heart} disabled={mine} aria-pressed={!!c.my_heart} data-testid={`comment-heart-${c.id}`}
            className={`flex items-center gap-1 rounded-full px-2 py-0.5 font-fredoka text-xs ${c.my_heart ? "text-primary" : "text-muted-foreground"} ${mine ? "cursor-default" : "hover:text-primary"}`}>
            <Heart className={`h-3.5 w-3.5 ${c.my_heart ? "fill-primary" : ""}`} /> {c.heart_count > 0 && c.heart_count}
          </button>
          {user && !user.is_guest && (
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <button type="button" data-testid={`comment-menu-${c.id}`} aria-label="Comment options" className="rounded-full p-1 text-muted-foreground hover:bg-muted hover:text-foreground"><MoreHorizontal className="h-4 w-4" /></button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="start" className="z-[2500]">
                {c.can_edit && Date.now() - new Date(c.created_at).getTime() < 15 * 60 * 1000 && <DropdownMenuItem onSelect={() => setEditing(true)} data-testid={`comment-edit-btn-${c.id}`}><Pencil className="mr-2 h-4 w-4" /> Edit</DropdownMenuItem>}
                {isHost && mine && !c.pinned && targetType === "event" && <DropdownMenuItem onSelect={() => pin(true)}><Pin className="mr-2 h-4 w-4" /> Pin as host update</DropdownMenuItem>}
                {isHost && c.pinned && <DropdownMenuItem onSelect={() => pin(false)}><Pin className="mr-2 h-4 w-4" /> Unpin</DropdownMenuItem>}
                {!mine && <DropdownMenuItem onSelect={() => onReport(c)} data-testid={`comment-report-${c.id}`}><Flag className="mr-2 h-4 w-4" /> Report</DropdownMenuItem>}
                {!mine && <DropdownMenuItem onSelect={block} data-testid={`comment-block-${c.id}`}><Ban className="mr-2 h-4 w-4" /> Block {c.user_name}</DropdownMenuItem>}
                {c.can_delete && <DropdownMenuItem onSelect={remove} className="text-destructive" data-testid={`comment-delete-${c.id}`}><Trash2 className="mr-2 h-4 w-4" /> {mine ? "Delete" : "Remove"}</DropdownMenuItem>}
              </DropdownMenuContent>
            </DropdownMenu>
          )}
        </div>
      </div>
    </li>
  );
}

// Flat comment thread for a vehicle, route, event or event photo.
export default function CommentsSection({ targetType, targetId, ownerLabel = "Owner", className = "", onCountChange: onCount }) {
  const { user } = useAuth();
  const { promptSignup } = useSignupPrompt();
  const onCountChange = (count) => {
    onCount?.(count);
    window.dispatchEvent(new CustomEvent("pg:comments-changed", { detail: { targetType, targetId, count } }));
  };
  const [data, setData] = useState(null);
  const [all, setAll] = useState(false);
  const [reporting, setReporting] = useState(null);
  const load = () => api.get("/comments", { params: { target_type: targetType, target_id: targetId } })
    .then(({ data: d }) => { setData(d); onCountChange?.(d.comments.length); }).catch(() => setData({ comments: [], failed: true }));
  useEffect(() => { setData(null); setAll(false); load(); }, [targetType, targetId]); // eslint-disable-line react-hooks/exhaustive-deps

  const post = async (body) => {
    const { data: c } = await api.post("/comments", { target_type: targetType, target_id: targetId, ...body });
    announceBadges(c.new_badges);
    if (c.pinned) return load();
    setData((d) => {
      onCountChange(d.comments.length + 1);
      return { ...d, comments: [c, ...d.comments] };
    });
  };
  const changed = (id) => (next, blockedId) => {
    if (next === "reload") return load();
    setData((d) => {
      let list = d.comments;
      if (blockedId) list = list.filter((x) => x.user_id !== blockedId);
      list = next ? list.map((x) => (x.id === id ? next : x)) : list.filter((x) => x.id !== id);
      onCountChange?.(list.length);
      return { ...d, comments: list };
    });
  };

  if (!data) return <div className={className}><Loader2 className="h-5 w-5 animate-spin text-muted-foreground" /></div>;
  const pinned = data.comments.filter((c) => c.pinned);
  const rest = data.comments.filter((c) => !c.pinned);
  const shown = all ? rest : rest.slice(0, PREVIEW);
  const isHost = !!data.can_host_update;
  return (
    <section data-testid={`comments-${targetType}`} className={className}>
      <h2 className="mb-3 flex items-center gap-2 font-fredoka text-lg font-bold text-foreground">
        <MessageCircle className="h-5 w-5 text-primary" /> Comments
        {data.comments.length > 0 && <span className="font-vt323 text-[13px] uppercase tracking-wider text-secondary">{data.comments.length}</span>}
      </h2>
      {data.can_comment ? (
        <Composer targetType={targetType} targetId={targetId} canHostUpdate={isHost} onSubmit={post} testid={`comment-composer-${targetType}`} />
      ) : (
        (!user || user.is_guest) && (
          <button type="button" data-testid="comments-signup" onClick={() => promptSignup("Create a free account to join the conversation.")}
            className="w-full rounded-xl border-2 border-dashed border-border bg-card p-3 text-left font-nunito text-sm text-muted-foreground transition-colors hover:border-primary hover:text-foreground">
            Add a comment… <span className="font-semibold text-primary">Sign up to join the conversation</span>
          </button>
        )
      )}
      {data.failed && <p className="mt-3 font-nunito text-sm text-muted-foreground">Couldn't load comments. <button type="button" onClick={load} className="font-semibold text-primary hover:underline">Try again</button></p>}
      {data.comments.length === 0 && !data.failed && <p data-testid="comments-empty" className="mt-3 font-nunito text-sm text-muted-foreground">No comments yet.</p>}
      <ul className="mt-4 flex flex-col gap-4">
        {[...pinned, ...shown].map((c) => (
          <CommentRow key={c.id} c={c} ownerLabel={ownerLabel} targetType={targetType} targetId={targetId} isHost={isHost} onChanged={changed(c.id)} onReport={setReporting} />
        ))}
      </ul>
      {rest.length > PREVIEW && (
        <button type="button" data-testid="comments-show-all" onClick={() => setAll((v) => !v)} className="mt-3 font-fredoka text-sm font-semibold text-primary hover:underline">
          {all ? "Show fewer" : `Show all ${rest.length} comments`}
        </button>
      )}
      <ReportDialog open={!!reporting} onClose={() => setReporting(null)} targetType="comment" targetId={reporting?.id} targetLabel="this comment" />
    </section>
  );
}
