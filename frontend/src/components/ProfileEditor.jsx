import { useState, useRef, useEffect } from "react";
import { toast } from "sonner";
import { Upload, Loader2, MapPin, Check, Search, X, Sparkles } from "lucide-react";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
  DialogFooter,
} from "@/components/ui/dialog";
import {
  Drawer, DrawerContent, DrawerHeader, DrawerTitle, DrawerDescription,
} from "@/components/ui/drawer";
import { useIsMobile } from "@/hooks/useIsMobile";
import api, { API } from "@/lib/api";
import { placeLabelFromAddress } from "@/lib/mapUtils";
import { SPECIAL_AVATARS } from "@/lib/avatars";
import { useAuth } from "@/context/AuthContext";
import { useSettings } from "@/context/SettingsContext";

const PRESET_AVATARS = Array.from({ length: 11 }, (_, i) => `/avatars/av${i + 1}.png`);

function PendingEmailNotice({ email, onChange }) {
  const [busy, setBusy] = useState("");
  const act = async (kind) => {
    setBusy(kind);
    try {
      if (kind === "resend") {
        await api.post("/profile/email-change/resend");
        toast.success(`Sent a new confirmation link to ${email}.`);
      } else {
        await api.delete("/profile/email-change");
        toast.success("Email change cancelled.");
        await onChange?.();
      }
    } catch (e) {
      const d = e.response?.data?.detail;
      toast.error(typeof d === "string" ? d : "Couldn't do that just now. Please try again.");
    } finally {
      setBusy("");
    }
  };
  return (
    <div data-testid="pending-email-notice" className="rounded-xl border-2 border-secondary/40 bg-secondary/10 px-3 py-2 font-nunito text-xs text-foreground">
      <span className="font-bold">Pending:</span> {email}. Check that inbox for a confirmation link. Your current email stays active until then.
      <div className="mt-1.5 flex gap-4">
        <button type="button" data-testid="pending-email-resend" disabled={!!busy} onClick={() => act("resend")} className="font-semibold text-primary hover:underline disabled:opacity-50">
          {busy === "resend" ? "Sending…" : "Resend link"}
        </button>
        <button type="button" data-testid="pending-email-cancel" disabled={!!busy} onClick={() => act("cancel")} className="font-semibold text-muted-foreground hover:underline disabled:opacity-50">
          {busy === "cancel" ? "Cancelling…" : "Cancel change"}
        </button>
      </div>
    </div>
  );
}

export default function ProfileEditor({ open, onOpenChange, user, onSaved }) {
  const { checkAuth, user: authUser } = useAuth();
  const { unlockedAvatars } = useSettings();
  const isMobile = useIsMobile();
  const [name, setName] = useState(user.name || "");
  const [email, setEmail] = useState(user.email || "");
  const [currentPassword, setCurrentPassword] = useState("");
  const [picture, setPicture] = useState(user.picture || "");
  const [bio, setBio] = useState(user.bio || "");
  const [dcRide, setDcRide] = useState(
    user.dream_ride ||
      (user.dream_car?.make
        ? `${user.dream_car.make}${user.dream_car.model ? ` ${user.dream_car.model}` : ""}`
        : "")
  );
  const [home, setHome] = useState(user.home_location || null);
  const [saving, setSaving] = useState(false);
  const fileRef = useRef(null);

  const [q, setQ] = useState("");
  const [results, setResults] = useState([]);
  const [searching, setSearching] = useState(false);

  useEffect(() => {
    if (!q || q.trim().length < 3) {
      setResults([]);
      return;
    }
    let cancelled = false;
    setSearching(true);
    const t = setTimeout(() => {
      fetch(`${API}/geo/search?q=${encodeURIComponent(q)}`)
        .then((r) => r.json())
        .then((d) => {
          if (cancelled) return;
          const seen = new Set();
          const opts = [];
          d.forEach((r) => {
            const label = placeLabelFromAddress(r.address);
            if (label && !seen.has(label)) {
              seen.add(label);
              opts.push({ name: label, lat: parseFloat(r.lat), lng: parseFloat(r.lon) });
            }
          });
          setResults(opts);
        })
        .catch(() => {})
        .finally(() => !cancelled && setSearching(false));
    }, 400);
    return () => {
      cancelled = true;
      clearTimeout(t);
    };
  }, [q]);

  const onUpload = (file) => {
    if (!file || !file.type.startsWith("image/")) return;
    const reader = new FileReader();
    reader.onload = () => {
      const img = new Image();
      img.onload = () => {
        const size = 256;
        const c = document.createElement("canvas");
        c.width = size;
        c.height = size;
        const ctx = c.getContext("2d");
        const s = Math.min(img.width, img.height);
        const sx = (img.width - s) / 2;
        const sy = (img.height - s) / 2;
        ctx.drawImage(img, sx, sy, s, s, 0, 0, size, size);
        setPicture(c.toDataURL("image/jpeg", 0.85));
      };
      img.src = reader.result;
    };
    reader.readAsDataURL(file);
  };

  const specialAvatars = SPECIAL_AVATARS.filter((a) => {
    if (a.gate === "owner") return authUser?.is_owner;
    if (a.gate === "admin") return authUser?.is_admin;
    if (a.gate === "supporter") return authUser?.is_supporter || authUser?.is_admin;
    // Easter-egg unlocks: admins get them all automatically.
    return authUser?.is_admin || (unlockedAvatars || []).includes(a.id);
  });
  const canEditEmail = user.auth_provider === "email";
  const emailChanged =
    canEditEmail && email.trim().toLowerCase() !== (user.email || "").toLowerCase();

  const save = async () => {
    if (!name.trim()) {
      toast.error("Driver name is required");
      return;
    }
    if (emailChanged && !currentPassword) {
      toast.error("Enter your current password to change your email");
      return;
    }
    setSaving(true);
    try {
      const payload = {
        name: name.trim(),
        picture: picture || null,
        bio,
        dream_ride: dcRide.trim(),
        home_location: home,
      };
      if (emailChanged) {
        payload.email = email.trim();
        payload.current_password = currentPassword;
      }
      await api.put("/profile", payload);
      if (emailChanged) {
        toast.success(`Profile saved. Check ${email.trim()} for a link to confirm your new email.`, { duration: 8000 });
        setEmail(user.email || "");
        setCurrentPassword("");
      } else {
        toast.success("Profile updated");
      }
      await checkAuth();
      onSaved && onSaved();
      onOpenChange(false);
    } catch (e) {
      const d = e.response?.data?.detail;
      toast.error(typeof d === "string" ? d : "Couldn't save profile. Please try again.");
    } finally {
      setSaving(false);
    }
  };

  const label = "font-fredoka text-sm font-semibold text-foreground";

  const body = (
    <div className="flex flex-col gap-6 py-2">
          {/* Avatar */}
          <div className="flex flex-col gap-2">
            <span className={label}>Avatar</span>
            <div className="flex flex-wrap gap-2.5">
              {PRESET_AVATARS.map((src) => (
                <button
                  key={src}
                  type="button"
                  data-testid={`avatar-${src.split("/").pop().replace(".png", "")}`}
                  onClick={() => setPicture(src)}
                  className={`relative h-14 w-14 overflow-hidden rounded-full transition-transform duration-150 hover:-translate-y-0.5 ${
                    picture === src ? "ring-2 ring-primary" : "ring-1 ring-border/60"
                  }`}
                >
                  <img src={src} alt="avatar option" className="h-full w-full object-cover" />
                  {picture === src && (
                    <span className="absolute inset-0 flex items-center justify-center bg-primary/30">
                      <Check className="h-5 w-5 text-primary-foreground" />
                    </span>
                  )}
                </button>
              ))}
              <button
                type="button"
                data-testid="avatar-upload-btn"
                onClick={() => fileRef.current?.click()}
                className="flex h-14 w-14 flex-col items-center justify-center gap-0.5 rounded-full border-2 border-dashed border-border text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
              >
                <Upload className="h-4 w-4" />
                <span className="font-vt323 text-[10px] uppercase">Upload</span>
              </button>
              {picture && picture.startsWith("data:") && (
                <div className="relative h-14 w-14 overflow-hidden rounded-full ring-2 ring-primary">
                  <img src={picture} alt="your avatar" className="h-full w-full object-cover" />
                  <span className="absolute inset-0 flex items-center justify-center bg-primary/30">
                    <Check className="h-5 w-5 text-primary-foreground" />
                  </span>
                </div>
              )}
              <input
                ref={fileRef}
                data-testid="avatar-file-input"
                type="file"
                accept="image/*"
                className="hidden"
                onChange={(e) => onUpload(e.target.files?.[0])}
              />
            </div>
            {specialAvatars.length > 0 && (
              <div className="mt-1 flex flex-col gap-2 rounded-xl border-2 border-dashed border-primary/40 bg-primary/5 p-3">
                <span className="flex items-center gap-1.5 font-vt323 text-[11px] uppercase tracking-widest text-primary">
                  <Sparkles className="h-3.5 w-3.5" /> Special avatars
                </span>
                <div className="flex flex-wrap gap-2.5">
                  {specialAvatars.map((a) => (
                    <button
                      key={a.id}
                      type="button"
                      data-testid={`avatar-special-${a.id}`}
                      onClick={() => setPicture(a.src)}
                      title={a.label}
                      className={`relative h-14 w-14 overflow-hidden rounded-full transition-transform duration-150 hover:-translate-y-0.5 ${
                        picture === a.src ? "ring-2 ring-primary" : "ring-1 ring-border/60"
                      }`}
                    >
                      <img src={a.src} alt={a.label} className="h-full w-full object-cover" />
                      {picture === a.src && (
                        <span className="absolute inset-0 flex items-center justify-center bg-primary/30">
                          <Check className="h-5 w-5 text-primary-foreground" />
                        </span>
                      )}
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* Driver name */}
          <div className="flex flex-col gap-2">
            <span className={label}>Driver name</span>
            <input
              data-testid="edit-name"
              className="input-cozy"
              value={name}
              maxLength={60}
              onChange={(e) => setName(e.target.value)}
              placeholder="Your driver name"
            />
          </div>

          {/* Email */}
          {canEditEmail && (
            <div className="flex flex-col gap-2">
              <span className={label}>Email address</span>
              <input
                data-testid="edit-email"
                type="email"
                className="input-cozy"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
              />
              {user.pending_email && !emailChanged && <PendingEmailNotice email={user.pending_email} onChange={checkAuth} />}
              {emailChanged && (
                <input
                  data-testid="edit-current-password"
                  type="password"
                  className="input-cozy"
                  value={currentPassword}
                  onChange={(e) => setCurrentPassword(e.target.value)}
                  placeholder="Current password (required to change email)"
                />
              )}
            </div>
          )}

          {/* Bio */}
          <div className="flex flex-col gap-2">
            <div className="flex items-center justify-between">
              <span className={label}>Bio</span>
              <span className="font-vt323 text-[11px] uppercase tracking-wider text-muted-foreground">
                {bio.length}/250
              </span>
            </div>
            <textarea
              data-testid="edit-bio"
              className="input-cozy min-h-[80px] resize-none"
              value={bio}
              maxLength={250}
              onChange={(e) => setBio(e.target.value)}
              placeholder="A short line about you and your rides…"
            />
          </div>

          {/* Dream ride */}
          <div className="flex flex-col gap-2">
            <span className={label}>Dream ride</span>
            <input
              data-testid="dream-ride-input"
              className="input-cozy"
              value={dcRide}
              maxLength={60}
              onChange={(e) => setDcRide(e.target.value)}
              placeholder="e.g. 1967 Shelby GT500, or a flying DeLorean"
            />
          </div>

          {/* Home location */}
          <div className="flex flex-col gap-2">
            <span className={label}>Garage location</span>
            {home ? (
              <div
                data-testid="home-selected"
                className="flex items-center justify-between rounded-xl border-2 border-border bg-card px-3 py-2.5"
              >
                <span className="flex items-center gap-2 font-nunito text-sm font-semibold text-foreground">
                  <MapPin className="h-4 w-4 text-primary" /> {home.name}
                </span>
                <button
                  type="button"
                  data-testid="home-clear"
                  onClick={() => {
                    setHome(null);
                    setQ("");
                  }}
                  className="text-muted-foreground hover:text-destructive"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>
            ) : (
              <div className="relative">
                <div className="flex items-center gap-2 rounded-xl border-2 border-border bg-card px-3">
                  <Search className="h-4 w-4 text-muted-foreground" />
                  <input
                    data-testid="home-search"
                    className="w-full bg-transparent py-2.5 font-nunito text-sm outline-none"
                    value={q}
                    onChange={(e) => setQ(e.target.value)}
                    placeholder="Search a city (e.g. Austin)"
                  />
                  {searching && <Loader2 className="h-4 w-4 animate-spin text-muted-foreground" />}
                </div>
                {results.length > 0 && (
                  <div className="absolute z-50 mt-1 w-full overflow-hidden rounded-xl border-2 border-border bg-card shadow-lg">
                    {results.map((r) => (
                      <button
                        key={r.name}
                        type="button"
                        data-testid={`home-option-${r.name}`}
                        onClick={() => {
                          setHome(r);
                          setResults([]);
                          setQ("");
                        }}
                        className="flex w-full items-center gap-2 px-3 py-2 text-left font-nunito text-sm text-foreground hover:bg-muted"
                      >
                        <MapPin className="h-3.5 w-3.5 text-primary" /> {r.name}
                      </button>
                    ))}
                  </div>
                )}
                <p className="mt-1 font-nunito text-xs text-muted-foreground">
                  City/area only — no exact address is stored.
                </p>
              </div>
            )}
          </div>
        </div>
  );

  const footerButtons = (
    <>
      <button
        type="button"
        data-testid="edit-cancel"
        onClick={() => onOpenChange(false)}
        className="btn-ghost-cozy px-5 py-2.5"
      >
        Cancel
      </button>
      <button
        type="button"
        data-testid="edit-save"
        onClick={save}
        disabled={saving}
        className="btn-primary-cozy flex items-center gap-2 px-5 py-2.5 disabled:opacity-60"
      >
        {saving && <Loader2 className="h-4 w-4 animate-spin" />} Save changes
      </button>
    </>
  );

  if (isMobile) {
    return (
      <Drawer open={open} onOpenChange={(o) => !saving && onOpenChange(o)}>
        <DrawerContent data-no-ptr data-testid="profile-editor" className="max-h-[92dvh] font-nunito">
          <DrawerHeader className="px-4 pb-2 pt-0 text-left">
            <DrawerTitle className="font-fredoka text-2xl font-bold text-foreground">Edit profile</DrawerTitle>
            <DrawerDescription className="font-nunito text-sm text-muted-foreground">
              Customize how you show up around the garage.
            </DrawerDescription>
          </DrawerHeader>
          <div data-no-ptr className="min-h-0 flex-1 overflow-y-auto overscroll-contain px-4">{body}</div>
          <div
            className="flex justify-end gap-2 border-t-2 border-border p-4"
            style={{ paddingBottom: "max(env(safe-area-inset-bottom), 1rem)" }}
          >
            {footerButtons}
          </div>
        </DrawerContent>
      </Drawer>
    );
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent
        data-testid="profile-editor"
        className="flex max-h-[88vh] max-w-lg flex-col gap-0 overflow-hidden rounded-2xl border-2 border-border p-0"
      >
        <DialogHeader className="px-6 pb-2 pt-6">
          <DialogTitle className="font-fredoka text-2xl font-bold">Edit profile</DialogTitle>
          <DialogDescription className="font-nunito">
            Customize how you show up around the garage.
          </DialogDescription>
        </DialogHeader>
        <div className="overflow-y-auto px-6 pb-4">{body}</div>
        <DialogFooter className="border-t-2 border-border px-6 py-4">{footerButtons}</DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
