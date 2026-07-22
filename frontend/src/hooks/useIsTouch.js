import { useState, useEffect } from "react";

// True on coarse-pointer (touch) devices — e.g. an iPhone in landscape, which is
// wider than the mobile breakpoint but still a touch device. Radix dropdown menus
// need two taps to open on touch, so touch devices get the tap-friendly Drawer.
export function useIsTouch() {
  const [touch, setTouch] = useState(
    typeof window !== "undefined" &&
      typeof window.matchMedia === "function" &&
      window.matchMedia("(pointer: coarse)").matches
  );
  useEffect(() => {
    if (typeof window.matchMedia !== "function") return undefined;
    const mq = window.matchMedia("(pointer: coarse)");
    const on = () => setTouch(mq.matches);
    on();
    mq.addEventListener("change", on);
    return () => mq.removeEventListener("change", on);
  }, []);
  return touch;
}
