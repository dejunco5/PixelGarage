import { NavLink } from "react-router-dom";
import { CORE_LINKS } from "@/lib/nav";
import { markScrollTop } from "@/lib/scrollIntent";
import { CreateRadial } from "@/components/CreateMenu";

// Mobile bottom tab bar. The center item is the "Create" action (raised + button
// that fans out Capture / Log route / Host event). Order comes from CORE_LINKS.
// Hidden on md+ (desktop uses the top nav).
export default function BottomTabBar() {
  return (
    <nav
      data-testid="bottom-tab-bar"
      className="fixed inset-x-0 bottom-0 z-50 border-t-2 border-border bg-card/95 backdrop-blur-xl md:hidden"
      style={{ paddingBottom: "env(safe-area-inset-bottom)" }}
    >
      <div className="mx-auto flex max-w-lg items-end justify-around">
        {CORE_LINKS.map(({ to, label, icon: Icon, testid }) => {
          const isScan = to === "/capture";
          if (isScan) {
            return <CreateRadial key={to} label={label} testid={testid} />;
          }
          return (
            <NavLink
              key={to}
              to={to}
              data-testid={`bottom-${testid}`}
              onClick={markScrollTop}
              className={({ isActive }) =>
                `flex flex-1 flex-col items-center gap-0.5 py-2 font-fredoka text-[11px] font-semibold transition-colors duration-150 ${
                  isActive ? "text-primary" : "text-muted-foreground"
                }`
              }
            >
              {({ isActive }) => (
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
              )}
            </NavLink>
          );
        })}
      </div>
    </nav>
  );
}
