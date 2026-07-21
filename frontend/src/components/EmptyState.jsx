// Cozy pixel-art empty state with the PixelGarage mascot.
export default function EmptyState({ title, description, testid, children }) {
  return (
    <div
      data-testid={testid || "empty-state"}
      className="flex flex-col items-center justify-center px-6 py-14 text-center"
    >
      <div className="mb-5 rounded-2xl border-2 border-b-4 border-border bg-[hsl(40_38%_94%)] p-3 shadow-[0_4px_0_0_hsl(var(--border))]">
        <img
          src="/mascot-car.png"
          alt="PixelGarage mascot"
          className="h-28 w-28 object-contain [image-rendering:pixelated]"
        />
      </div>
      <h3 className="font-fredoka text-xl font-bold text-foreground">{title}</h3>
      {description && (
        <p className="mt-1.5 max-w-sm font-nunito text-sm text-muted-foreground">{description}</p>
      )}
      {children && <div className="mt-5 flex flex-wrap items-center justify-center gap-3">{children}</div>}
    </div>
  );
}
