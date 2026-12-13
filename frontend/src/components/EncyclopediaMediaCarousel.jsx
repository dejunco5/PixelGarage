import { useEffect, useRef, useState } from "react";
import api, { mediaUrl } from "@/lib/api";
import CardMediaToggle from "@/components/CardMediaToggle";
import SpriteVignette from "@/components/SpriteVignette";
import useFlipClass from "@/lib/useFlipClass";
import { Skeleton } from "@/components/Skeleton";
import { Carousel, CarouselContent, CarouselItem, CarouselPrevious, CarouselNext } from "@/components/ui/carousel";

function Slide({ item, alt, testid }) {
  const both = Boolean(item.sprite && item.photo);
  const [mode, setMode] = useState(item.sprite ? "sprite" : "photo");
  const [failed, setFailed] = useState(false);
  const flipCls = useFlipClass(mode);
  const src = mode === "sprite" ? item.sprite : item.photo;
  return (
    <div className="relative h-full w-full">
      {failed ? (
        <div className="h-full w-full bg-muted" />
      ) : (
        <img
          key={mode}
          src={mediaUrl(src)}
          alt={alt}
          loading="lazy"
          draggable={false}
          className={`h-full w-full select-none object-cover object-center ${flipCls}`}
          onError={() => setFailed(true)}
        />
      )}
      {mode === "sprite" && !failed && <SpriteVignette />}
      {both && (
        <div className="absolute left-3 top-3">
          <CardMediaToggle mode={mode} setMode={(m) => { setFailed(false); setMode(m); }} testid={`${testid}-toggle`} />
        </div>
      )}
    </div>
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

  const [scrolling, setScrolling] = useState(false);
  const idleTimer = useRef(null);
  useEffect(() => {
    if (!api_) return undefined;
    const onSelect = () => setIndex(api_.selectedScrollSnap());
    // Arrows show while the carousel is moving, then fade shortly after it settles.
    const onScroll = () => {
      setScrolling(true);
      clearTimeout(idleTimer.current);
      idleTimer.current = setTimeout(() => setScrolling(false), 1200);
    };
    onSelect();
    api_.on("select", onSelect);
    api_.on("scroll", onScroll);
    return () => {
      api_.off("select", onSelect);
      api_.off("scroll", onScroll);
      clearTimeout(idleTimer.current);
    };
  }, [api_]);

  // Square like the garage info screen's artwork frame, capped so it fits on screen.
  const frame = "relative mx-auto aspect-square w-full max-w-[62vh] overflow-hidden rounded-2xl border-2 border-border bg-muted";
  if (items === null) return <Skeleton className="mx-auto aspect-square w-full max-w-[62vh] rounded-2xl" />;
  if (!items.length) {
    return (
      <div data-testid={`${testid}-empty`} className={`${frame} flex items-center justify-center text-muted-foreground`}>
        <Icon className="h-16 w-16" />
      </div>
    );
  }

  const arrowCls = `border-2 bg-card/90 backdrop-blur transition-opacity duration-200 focus-visible:opacity-100 group-hover:opacity-100 ${
    scrolling ? "opacity-100" : "opacity-0"
  }`;
  return (
    <div data-testid={testid} className={`group ${frame}`}>
      <Carousel setApi={setApi} opts={{ loop: items.length > 1 }} className="h-full [&>div]:h-full" aria-label="Photos and artwork">
        <CarouselContent className="-ml-0 h-full">
          {items.map((item, i) => (
            <CarouselItem key={`${item.sprite || item.photo}-${i}`} className="h-full pl-0">
              <Slide item={item} alt={alt} testid={`${testid}-${i}`} />
            </CarouselItem>
          ))}
        </CarouselContent>
        {items.length > 1 && (
          <>
            <CarouselPrevious data-testid={`${testid}-prev`} className={`left-3 h-9 w-9 ${arrowCls}`} />
            <CarouselNext data-testid={`${testid}-next`} className={`right-3 h-9 w-9 ${arrowCls}`} />
          </>
        )}
      </Carousel>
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
