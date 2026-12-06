// Premium framing for neutral-background sprites: a subtle vignette so the flat
// studio-grey reads as an intentional studio shot (used where sprites display).
export default function SpriteVignette({ className = "", testid }) {
  return (
    <div
      aria-hidden
      data-testid={testid}
      className={`sprite-vignette-overlay pointer-events-none absolute inset-0 ${className}`}
    />
  );
}
