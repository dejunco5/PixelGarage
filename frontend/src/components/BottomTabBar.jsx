import { NavLink } from "react-router-dom";
import { CORE_LINKS } from "@/lib/nav";

// Mobile bottom tab bar. Scan is pulled to the center as a raised, accent
// action button (the app's primary action); the other 4 flank it 2-per-side.
// Hidden on md+ (desktop uses the top nav).
const byPath = Object.fromEntries(CORE_LINKS.map((l) => [l.to, l]));
const ORDER = ["/routes", "/garage", "/scan", "/feed", "/map"];
const TABS = ORDER.map((to) => byPath[to]).filter(Boolean);

export default function BottomTabBar() {
  return (
    <nav
      data-testid="bottom-tab-bar"
      className="fixed inset-x-0 bottom-0 z-50 border-t-2 border-border bg-card/95 backdrop-blur-xl md:hidden"
      style={{ paddingBottom: "env(safe-area-inset-bottom)" }}
    >
      <div className="mx-auto flex max-w-lg items-end justify-around">
        {TABS.map(({ to, label, icon: Icon, testid }) => {
          const isScan = to === "/scan";
          return (
            <NavLink
              key={to}
              to={to}
              data-testid={`bottom-${testid}`}
              className={({ isActive }) =>
                `flex flex-1 flex-col items-center gap-0.5 font-fredoka text-[11px] font-semibold transition-colors duration-150 ${
                  isScan ? "pb-1.5" : "py-2"
                } ${isActive && !isScan ? "text-primary" : isScan ? "text-primary" : "text-muted-foreground"}`
              }
            >
              {({ isActive }) =>
                isScan ? (
                  <>
                    <span
                      className={`-mt-6 flex h-14 w-14 items-center justify-center rounded-2xl border-2 border-card shadow-lg transition-transform duration-150 active:scale-95 ${
                        isActive
                          ? "bg-primary text-primary-foreground"
                          : "bg-primary text-primary-foreground"
                      }`}
                    >
                      <Icon className="h-7 w-7" />
                    </span>
                    {label}
                  </>
                ) : (
                  <>
                    <span
                      className={`flex h-8 w-full max-w-[3.5rem] items-center justify-center rounded-xl transition-colors ${
                        isActive ? "bg-primary/15" : ""
                      }`}
                    >
                      <Icon className="h-5 w-5" />
                    </span>
                    {label}
                  </>
                )
              }
            </NavLink>
          );
        })}
      </div>
    </nav>
  );
}
