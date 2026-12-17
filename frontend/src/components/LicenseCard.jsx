import { Star, MapPin, Pencil, IdCard, Car } from "lucide-react";
import TierPills from "@/components/TierPills";
import { ringClass } from "@/lib/tier";
import { FRAME_CLASS } from "@/lib/frames";
import { mediaUrl } from "@/lib/api";

// Turn an opaque user id into a fun, stable license number: "AG 4F2A 91C7".
function licenseNumber(userId) {
  const raw = String(userId || "").replace(/[^a-z0-9]/gi, "").toUpperCase();
  const s = (raw.slice(-8) || "ARTGARAG").padStart(8, "0").slice(0, 8);
  return `AG ${s.slice(0, 4)} ${s.slice(4, 8)}`;
}

function classLabel(u) {
  if (!u) return "Driver";
  if (u.is_owner) return "Owner";
  if (u.is_admin) return "Admin";
  if (u.is_supporter) return "Supporter";
  return "Driver";
}

function fmtDate(d) {
  if (!d) return "—/—/—";
  const dt = new Date(d);
  if (isNaN(dt.getTime())) return "—/—/—";
  const mm = String(dt.getMonth() + 1).padStart(2, "0");
  const dd = String(dt.getDate()).padStart(2, "0");
  const yy = String(dt.getFullYear()).slice(-2);
  return `${mm}/${dd}/${yy}`;
}

// A tiny pixel-art "Art Garage" state flag: horizontal stripes + emblem canton.
function PixelFlag() {
  return (
    <div className="relative h-9 w-12 shrink-0 -rotate-1 overflow-hidden rounded-[3px] border-2 border-primary-foreground/50 shadow-sm">
      <div
        className="absolute inset-0"
        style={{
          backgroundImage:
            "repeating-linear-gradient(to bottom, rgba(255,255,255,0.22) 0 4px, transparent 4px 8px)",
        }}
      />
      <div className="absolute inset-0 flex items-center justify-center">
        <img
          src="/icon-192.png"
          alt=""
          aria-hidden="true"
          className="h-5 w-5 rounded-[2px] border border-primary-foreground/50"
        />
      </div>
    </div>
  );
}

function Field({ label, value, icon: Icon, testid, mono = false }) {
  const empty = value === undefined || value === null || value === "";
  return (
    <div className="min-w-0">
      <p className="font-data text-fine text-muted-foreground">{label}</p>
      <p
        data-testid={testid}
        className={`flex items-center gap-1.5 truncate font-fredoka text-body font-bold ${
          empty ? "text-muted-foreground/60" : "text-foreground"
        } ${mono ? "tracking-wider" : ""}`}
      >
        {Icon && <Icon className="icon-sm shrink-0 text-accent" />}
        <span className="truncate">{empty ? "—" : value}</span>
      </p>
    </div>
  );
}

export default function LicenseCard({
  testidPrefix = "profile",
  name,
  picture,
  statusUser,
  frame,
  bio,
  dreamCar,
  dreamRide,
  location,
  userId,
  issued,
  expires,
  stats = [],
  onEdit,
  editDisabled = false,
  editTitle,
}) {
  const dream = (dreamRide && dreamRide.trim())
    ? dreamRide.trim()
    : dreamCar?.make
    ? `${dreamCar.make}${dreamCar.model ? ` ${dreamCar.model}` : ""}`
    : "";
  const cls = classLabel(statusUser);
  const glow = frame ? (FRAME_CLASS[frame] || "") : ringClass(statusUser);
  const hasPills =
    statusUser?.is_admin || statusUser?.is_supporter || statusUser?.is_owner;

  return (
    <div
      data-testid={`${testidPrefix}-license`}
      className="relative overflow-hidden rounded-2xl border-[3px] border-foreground/15 bg-card shadow-[6px_6px_0_0_hsl(var(--foreground)/0.12)]"
    >
      {/* Logo watermark */}
      <img
        src="/icon-192.png"
        alt=""
        aria-hidden="true"
        className="pointer-events-none absolute -bottom-10 -right-8 h-60 w-60 rotate-12 select-none opacity-[0.05]"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 opacity-[0.5]"
        style={{
          backgroundImage:
            "repeating-linear-gradient(115deg, hsl(var(--primary)/0.03) 0 2px, transparent 2px 22px)",
        }}
      />

      {/* Banner */}
      <div className="relative flex items-center justify-between gap-3 border-b-[3px] border-foreground/15 bg-accent px-4 py-2.5 text-accent-foreground">
        <div className="flex items-center gap-2.5">
          <PixelFlag />
          <div className="leading-tight">
            <p className="font-fredoka text-body font-extrabold tracking-wide sm:text-sub">
              ART GARAGE
            </p>
            <p className="font-data text-fine opacity-90">
              Driver’s License
            </p>
          </div>
        </div>
        {onEdit ? (
          <button
            data-testid="edit-profile-btn"
            onClick={onEdit}
            disabled={editDisabled}
            title={editTitle}
            className="btn-ghost-cozy btn-sm disabled:pointer-events-none disabled:opacity-50"
          >
            <Pencil className="icon-sm" /> Edit
          </button>
        ) : (
          <span className="flex items-center gap-1.5 rounded-lg border-2 border-primary-foreground/40 px-2.5 py-1 font-data text-fine">
            <IdCard className="icon-sm" /> DL
          </span>
        )}
      </div>

      {/* Body */}
      <div className="relative grid gap-5 p-5 sm:grid-cols-[auto_1fr]">
        {/* Photo */}
        <div className="flex flex-col items-center gap-2">
          <div className="rounded-full border-[3px] border-foreground/15 bg-background p-1.5">
            {picture ? (
              <img
                data-testid={`${testidPrefix}-avatar`}
                src={mediaUrl(picture)}
                alt="Profile avatar"
                className={`h-28 w-28 rounded-full object-cover ${glow}`}
              />
            ) : (
              <div
                data-testid={`${testidPrefix}-avatar`}
                className={`flex h-28 w-28 items-center justify-center rounded-full bg-accent/15 ${glow}`}
              >
                <Car className="icon-feature text-accent" />
              </div>
            )}
          </div>
          <span className="font-data text-fine text-muted-foreground">
            Photo
          </span>
        </div>

        {/* Fields */}
        <div className="flex min-w-0 flex-col gap-3">
          <div>
            <p className="font-data text-fine text-muted-foreground">
              Driver
            </p>
            <h1
              data-testid={`${testidPrefix}-name`}
              className="font-fredoka text-page font-bold leading-tight tracking-tight text-foreground"
            >
              {name || "Driver"}
            </h1>
          </div>

          {hasPills && <TierPills user={statusUser} testidPrefix={testidPrefix} />}

          <div className="grid grid-cols-2 gap-x-4 gap-y-3">
            <Field label="Class" value={cls} />
            <Field label="Licence No." value={licenseNumber(userId)} mono />
            <Field label="Dream Ride" value={dream} icon={Star} testid={`${testidPrefix}-dream-car`} />
            <Field label="Garage" value={location} icon={MapPin} testid={`${testidPrefix}-home`} />
            <Field label="Issued" value={fmtDate(issued)} testid={`${testidPrefix}-issued`} mono />
            <Field label="Expires" value={fmtDate(expires)} testid={`${testidPrefix}-expires`} mono />
          </div>

          {bio && (
            <p
              data-testid={`${testidPrefix}-bio`}
              className="max-w-xl border-t-2 border-dashed border-border pt-2.5 font-nunito text-body italic text-foreground/80"
            >
              “{bio}”
            </p>
          )}

          {/* Pixel signature */}
          <div className="mt-auto max-w-[16rem] pt-1">
            <p
              data-testid={`${testidPrefix}-signature`}
              className="-rotate-1 truncate data-display leading-none text-accent"
              style={{ letterSpacing: "0.02em" }}
            >
              {name || "Driver"}
            </p>
            <div className="mt-0.5 border-t-2 border-foreground/25" />
            <p className="mt-1 font-data text-fine text-muted-foreground">
              Signature
            </p>
          </div>
        </div>
      </div>

      {/* Footer: endorsements + barcode */}
      <div className="relative flex items-center justify-between gap-3 border-t-[3px] border-foreground/15 bg-muted/40 px-4 py-2.5">
        <div className="flex flex-wrap gap-x-5 gap-y-1">
          {stats.map((s) => (
            <div key={s.label} className="flex items-baseline gap-1.5">
              <span className="font-data text-sub text-foreground">{s.value}</span>
              <span className="font-data text-fine text-muted-foreground">
                {Number(s.value) === 1 ? s.label.replace(/s$/, "") : s.label}
              </span>
            </div>
          ))}
        </div>
        <div
          aria-hidden="true"
          className="h-6 w-24 shrink-0 rounded-sm sm:w-32"
          style={{
            backgroundImage:
              "repeating-linear-gradient(90deg, hsl(var(--foreground)) 0 1px, transparent 1px 3px, hsl(var(--foreground)) 3px 5px, transparent 5px 6px, hsl(var(--foreground)) 6px 9px, transparent 9px 12px)",
            opacity: 0.55,
          }}
        />
      </div>
    </div>
  );
}
