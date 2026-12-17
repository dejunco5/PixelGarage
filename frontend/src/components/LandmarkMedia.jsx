import { mediaUrl } from "@/lib/api";
import { categoryOf, creditLine } from "@/lib/landmarks";

// Landmark media: the Commons photo, or the category placeholder (stripes + category icon) when there's none.
export function LandmarkImage({ lm, className = "h-full w-full", testid }) {
  if (lm?.photo?.thumb || lm?.thumb) {
    return <img data-testid={testid} src={mediaUrl(lm.photo?.thumb || lm.thumb)} alt="" loading="lazy" className={`${className} object-cover`} />;
  }
  const { Icon } = categoryOf(lm?.category);
  return (
    <span data-testid={testid ? `${testid}-placeholder` : undefined} data-category={lm?.category}
      className={`${className} flex items-center justify-center bg-muted text-muted-foreground`}
      style={{ backgroundImage: "repeating-linear-gradient(135deg, hsl(var(--border) / 0.45) 0 12px, transparent 12px 24px)" }}>
      <Icon className="icon-feature-lg" aria-hidden="true" />
    </span>
  );
}

// "Photo: <author> · <licence>", linked to the Commons file page. Only rendered when a Commons photo is shown.
export function PhotoCredit({ photo, testid = "landmark-photo-credit" }) {
  if (!photo?.thumb || !photo.licence) return null; // member photos (Phase 26) have no Commons credit
  return (
    <a data-testid={testid} href={photo.page} target="_blank" rel="noreferrer noopener"
      className="mt-1.5 block truncate font-nunito text-fine text-muted-foreground hover:text-primary hover:underline">
      {creditLine(photo)}
    </a>
  );
}
