import { useEffect, useState } from "react";
import { Palette, Camera } from "lucide-react";
import api, { mediaUrl } from "@/lib/api";
import { Skeleton } from "@/components/Skeleton";
import { Carousel, CarouselContent, CarouselItem, CarouselPrevious, CarouselNext } from "@/components/ui/carousel";

function Slide({ item, alt }) {
  const [failed, setFailed] = useState(false);
  if (failed) return <div className="h-full w-full bg-muted" />;
  return (
    <img
      src={mediaUrl(item.src)}
      alt={alt}
      loading="lazy"
      draggable={false}
      className="h-full w-full select-none rounded-xl object-cover object-center"
      onError={() => setFailed(true)}
    />
  );
}

// Shuffled community artwork + photos of a model (or one version), filling the page's top frame.
export default function EncyclopediaMediaCarousel({ modelKey, toy, version = "", alt, Icon, testid = "encyclopedia-carousel" }) {
  const [items, setItems] = useState(null);
  const [api_, setApi] = useState(null);
  const [index, setIndex] = useState(0);

  useEffect(() => {
    let live = true;
    setItems(null);
    const params = new URLSearchParams({ toy: String(!!toy) });
    if (version) params.set("version", version);
    api.get(`/encyclopedia/models/${encodeURIComponent(modelKey)}/media?${params}`)
      .then(({ data }) => live && setItems(data.items || []))
      .catch(() => live && setItems([]));
    return () => { live = false; };
  }, [modelKey, toy, version]);

  useEffect(() => {
    if (!api_) return undefined;
    const onSelect = () => setIndex(api_.selectedScrollSnap());
    onSelect();
    api_.on("select", onSelect);
    return () => api_.off("select", onSelect);
  }, [api_]);

  // Square like the garage info screen's artwork frame, capped so it fits on screen.
  const frame = "relative mx-auto aspect-square w-full max-w-[62vh] overflow-hidden rounded-2xl border-2 border-border bg-muted p-2";
  if (items === null) return <Skeleton className="mx-auto aspect-square w-full max-w-[62vh] rounded-2xl" />;
  if (!items.length) {
    return (
      <div data-testid={`${testid}-empty`} className={`${frame} flex items-center justify-center text-muted-foreground`}>
        <Icon className="h-16 w-16" />
      </div>
    );
  }

  const current = items[index] || items[0];
  return (
    <div data-testid={testid} className={frame}>
      <Carousel setApi={setApi} opts={{ loop: items.length > 1 }} className="h-full overflow-hidden rounded-xl [&>div]:h-full" aria-label="Photos and artwork">
        <CarouselContent className="-ml-0 h-full">
          {items.map((item, i) => (
            <CarouselItem key={`${item.src}-${i}`} className="h-full pl-0">
              <Slide item={item} alt={alt} />
            </CarouselItem>
          ))}
        </CarouselContent>
        {items.length > 1 && (
          <>
            <CarouselPrevious data-testid={`${testid}-prev`} className="left-3 h-9 w-9 border-2 bg-card/90 backdrop-blur" />
            <CarouselNext data-testid={`${testid}-next`} className="right-3 h-9 w-9 border-2 bg-card/90 backdrop-blur" />
          </>
        )}
      </Carousel>
      <span
        data-testid={`${testid}-kind`}
        className="pointer-events-none absolute left-3 top-3 inline-flex items-center gap-1 rounded-full bg-card/90 px-2.5 py-1 font-nunito text-xs font-semibold text-foreground backdrop-blur"
      >
        {current.kind === "artwork" ? <Palette className="h-3.5 w-3.5" /> : <Camera className="h-3.5 w-3.5" />}
        {current.kind === "artwork" ? "Artwork" : "Photo"}
      </span>
      {items.length > 1 && (
        <span
          data-testid={`${testid}-count`}
          className="pointer-events-none absolute bottom-3 right-3 rounded-full bg-card/90 px-2.5 py-1 font-nunito text-xs font-semibold text-foreground backdrop-blur"
        >
          {index + 1} / {items.length}
        </span>
      )}
    </div>
  );
}
