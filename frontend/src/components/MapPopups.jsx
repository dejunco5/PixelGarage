import { useNavigate } from "react-router-dom";
import { mediaUrl } from "@/lib/api";
import { VehicleTitle, CardPerson, INFO_DATE_CLASS } from "@/components/InfoBlocks";
import RelativeDate from "@/components/RelativeDate";
import RoutePreview from "@/components/RoutePreview";
import { Skeleton } from "@/components/Skeleton";
import { eventDateBadge, eventTime } from "@/lib/eventUtils";
import { categoryOf } from "@/lib/landmarks";
import { LandmarkImage } from "@/components/LandmarkMedia";
import PinGlyph from "@/components/PinGlyph";

const DATE_CLASS = `shrink-0 font-nunito text-fine ${INFO_DATE_CLASS}`;
const COVER_STRIPES = { backgroundImage: "repeating-linear-gradient(135deg, hsl(var(--primary) / 0.10) 0 12px, transparent 12px 24px)" };

// Shared map pop-up: image, title, then "<label> by" person and date. Tapping opens the info page over the map.
function MapPopupCard({ testid, onOpen, image, title, person, date }) {
  const navigate = useNavigate();
  const onKey = (e) => {
    if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onOpen(); }
  };
  return (
    <div data-testid={testid} role="button" tabIndex={0} onClick={onOpen} onKeyDown={onKey} className="w-52 cursor-pointer">
      <div className="mb-2 h-28 w-full overflow-hidden rounded-lg border-2 border-border bg-muted">{image}</div>
      <p data-testid={`${testid}-title`} className="truncate font-fredoka text-body font-semibold text-foreground hover:text-primary">{title}</p>
      <div className="mt-1.5 flex items-center justify-between gap-2">
        <button
          data-testid={`${testid}-person`}
          onClick={(e) => { e.stopPropagation(); if (person.userId) navigate(`/u/${person.userId}`); }}
          disabled={!person.userId}
          className="flex min-w-0 items-center gap-1.5 text-left disabled:cursor-default"
        >
          <CardPerson label={person.label} name={person.name} picture={person.picture} frame={person.frame} linked={!!person.userId} />
        </button>
        {date}
      </div>
    </div>
  );
}

export function ScanPopup({ point, detail, onOpen }) {
  const img = mediaUrl(detail && (detail.sprite_image || detail.original_image));
  return (
    <MapPopupCard
      testid={`map-scan-open-${point.id}`}
      onOpen={() => onOpen(point.id)}
      image={img ? <img src={img} alt="" className="h-full w-full object-cover" /> : <Skeleton className="h-full w-full rounded-none" />}
      title={<VehicleTitle make={point.make} model={point.model} />}
      person={{ label: "Spotted by", name: point.user_name, picture: point.user_picture, frame: point.user_avatar_frame, userId: point.user_id }}
      date={<RelativeDate iso={point.spotted_at || point.created_at} testid={`map-scan-date-${point.id}`} className={DATE_CLASS} />}
    />
  );
}

export function RoutePopup({ r, onOpen }) {
  return (
    <MapPopupCard
      testid={`map-route-card-${r.id}`}
      onOpen={() => onOpen(r.id)}
      image={r.path
        ? <div className="h-full w-full p-1"><RoutePreview path={r.path} className="h-full w-full" /></div>
        : <Skeleton className="h-full w-full rounded-none" />}
      title={r.name}
      person={{ label: "Driven by", name: r.user_name, picture: r.user_picture, frame: r.user_avatar_frame, userId: r.user_id }}
      date={<RelativeDate iso={r.driven_at || r.created_at} testid={`map-route-date-${r.id}`} className={DATE_CLASS} />}
    />
  );
}

// Landmark pop-up (Phase 25): image (or the category placeholder), name and category.
export function LandmarkPopup({ lm, onOpen }) {
  const { Icon, label } = categoryOf(lm.category);
  const onKey = (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onOpen(lm.id); } };
  return (
    <div data-testid={`map-landmark-card-${lm.id}`} role="button" tabIndex={0} onClick={() => onOpen(lm.id)} onKeyDown={onKey} className="w-52 cursor-pointer">
      <div className="mb-2 h-28 w-full overflow-hidden rounded-lg border-2 border-border bg-muted"><LandmarkImage lm={lm} testid={`map-landmark-image-${lm.id}`} /></div>
      <p data-testid={`map-landmark-card-${lm.id}-title`} className="truncate font-fredoka text-body font-semibold text-foreground hover:text-primary">{lm.name}</p>
      <p data-testid={`map-landmark-category-${lm.id}`} className="mt-1 flex items-center gap-1.5 font-nunito text-detail text-muted-foreground">
        <PinGlyph kind="landmark" Icon={Icon} /> <span className="truncate">{label}</span>
      </p>
    </div>
  );
}

export function EventPopup({ ev, onOpen }) {
  return (
    <MapPopupCard
      testid={`map-event-card-${ev.id}`}
      onOpen={() => onOpen(ev.id)}
      image={ev.cover_image
        ? <img src={mediaUrl(ev.cover_image)} alt="" className="h-full w-full object-cover" />
        : <span aria-hidden="true" className="block h-full w-full" style={COVER_STRIPES} />}
      title={ev.title}
      person={{ label: "Hosted by", name: ev.creator_name || "A driver", picture: ev.creator_picture, frame: ev.creator_avatar_frame, userId: ev.creator_id }}
      date={
        <span data-testid={`map-event-when-${ev.id}`} className="shrink-0 text-right font-nunito text-fine leading-tight text-muted-foreground">
          <span className={`block ${INFO_DATE_CLASS}`}>{eventDateBadge(ev.start_at, ev.event_tz)}</span>
          <span className="block">{eventTime(ev.start_at, ev.event_tz)}</span>
        </span>
      }
    />
  );
}
