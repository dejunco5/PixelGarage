import { useState } from "react";
import { createPortal } from "react-dom";
import { useNavigate } from "react-router-dom";
import { Camera, Route as RouteIcon, CalendarDays, Plus, Landmark } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { useSignupPrompt } from "@/context/SignupPromptContext";
import { markScrollTop } from "@/lib/scrollIntent";

// The four create actions, shared by the mobile radial and the desktop dropdown.
export const CREATE_OPTIONS = [
  { id: "vehicle", label: "Capture a vehicle", short: "Capture", Icon: Camera },
  { id: "route", label: "Add a route", short: "Route", Icon: RouteIcon },
  { id: "event", label: "Host an event", short: "Event", Icon: CalendarDays },
  { id: "landmark", label: "Suggest a landmark", short: "Landmark", Icon: Landmark },
];

function useCreateActions() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const { promptSignup } = useSignupPrompt();

  const run = (id) => {
    markScrollTop();
    if (id === "vehicle") {
      navigate("/capture");
    } else if (id === "route") {
      if (user?.is_guest) promptSignup("Create a free account to record and save routes.");
      else navigate("/routes/new");
    } else if (id === "event") {
      if (user?.is_guest) promptSignup("Sign up for a free account to host an event.");
      else navigate("/events/new");
    } else if (id === "landmark") {
      if (user?.is_guest) promptSignup("Create a free account to suggest landmarks.");
      else navigate("/landmarks/suggest");
    }
  };

  return { run };
}

// Empty-state CTA: the one highlighted create action that fits the screen.
export function CreateButton({ id, testid, highlight = true, compact = false }) {
  const { run } = useCreateActions();
  const { label, Icon } = CREATE_OPTIONS.find((o) => o.id === id);
  return (
    <button
      type="button"
      data-testid={testid}
      onClick={() => run(id)}
      className={`${highlight ? "btn-primary-cozy" : "btn-ghost-cozy"} ${compact ? "btn-md whitespace-nowrap" : "btn-lg"}`}
    >
      <Icon className="icon-md" /> {label}
    </button>
  );
}

// Mobile bottom-bar center button: a raised "+" that fans out the three create
// options as a speed-dial above it. Replaces the old direct Capture link.
export function CreateRadial({ label = "Create", testid = "nav-capture" }) {
  const { run } = useCreateActions();
  const [open, setOpen] = useState(false);

  const choose = (id) => { setOpen(false); run(id); };

  // Arc offsets (px) from the "+" center: four cards on a semi-circle. Neighbours sit 74–80px apart, more than the
  // 72px card width, so cards never overlap, and the outer edge (114 + 36px) fits a 320px screen.
  const ARC = [
    { dx: -114, dy: -52 },
    { dx: -40, dy: -116 },
    { dx: 40, dy: -116 },
    { dx: 114, dy: -52 },
  ];

  const maskFade = "linear-gradient(to top, black 0%, black 42%, transparent 100%)";

  return (
    <>
      {/* Reserve the center slot so the bar's other tabs stay evenly spaced.
          The real "+" button is rendered in the portal below so it can sit
          above the blur overlay. */}
      <div className="flex flex-1 flex-col items-center gap-0.5 py-2" aria-hidden="true">
        <span className="h-8 w-full max-w-[3.5rem]" />
        <span className="font-fredoka text-detail font-semibold text-transparent">New</span>
      </div>

      {createPortal(
        <div className="md:hidden">
          {open && (
            <button
              type="button"
              aria-label="Close create menu"
              data-testid="create-radial-backdrop"
              onClick={() => setOpen(false)}
              className="fixed inset-0 z-[1101] bg-transparent"
            />
          )}

          {open && (
            <div
              aria-hidden="true"
              className="pointer-events-none fixed inset-x-0 bottom-0 z-[1102] h-96 bg-background/35 backdrop-blur-lg"
              style={{ WebkitMaskImage: maskFade, maskImage: maskFade }}
            />
          )}

          <div
            className={`fixed bottom-0 left-1/2 flex -translate-x-1/2 flex-col items-center transition-[z-index] ${open ? "z-[1103]" : "z-50"}`}
            style={{ paddingBottom: "env(safe-area-inset-bottom)" }}
          >
            <div className="relative -mt-6">
              {CREATE_OPTIONS.map(({ id, label: optLabel, short, Icon }, i) => (
                <button
                  key={id}
                  type="button"
                  data-testid={`create-opt-${id}`}
                  onClick={() => choose(id)}
                  aria-label={optLabel}
                  style={{
                    transform: open
                      ? `translate(calc(-50% + ${ARC[i].dx}px), calc(-50% + ${ARC[i].dy}px)) scale(1)`
                      : "translate(-50%, -50%) scale(0.3)",
                    opacity: open ? 1 : 0,
                    transitionDelay: open ? `${i * 45}ms` : "0ms",
                  }}
                  className={`tap-surface absolute left-1/2 top-1/2 flex w-[4.5rem] flex-col items-center gap-0.5 rounded-2xl border-2 border-b-4 border-border bg-card px-2 py-2 text-primary shadow-lg transition-all duration-200 active:translate-y-0.5 active:border-b-2 ${
                    open ? "pointer-events-auto" : "pointer-events-none"
                  }`}
                >
                  <Icon className="icon-lg" />
                  <span className="whitespace-nowrap font-fredoka text-fine font-bold text-foreground">
                    {short}
                  </span>
                </button>
              ))}

              <button
                type="button"
                data-testid={`bottom-${testid}`}
                aria-expanded={open}
                aria-label="Create"
                onClick={() => setOpen((o) => !o)}
                className="btn-primary-cozy btn-icon relative h-14 w-14 shadow-lg"
              >
                <Plus className={`icon-xl transition-transform duration-200 ${open ? "rotate-45" : ""}`} />
              </button>
            </div>
            <span className="pb-1.5 font-fredoka text-detail font-semibold text-primary">{label}</span>
          </div>
        </div>,
        document.body
      )}
    </>
  );
}

// Desktop top-nav create button: a "+" that opens a dropdown of the three options.
export function DesktopCreateMenu() {
  const { run } = useCreateActions();
  const [open, setOpen] = useState(false);

  const choose = (id) => { setOpen(false); run(id); };

  return (
    <div className="relative">
      <button
        type="button"
        data-testid="nav-capture"
        aria-expanded={open}
        onClick={() => setOpen((o) => !o)}
        className={`tap-surface flex items-center gap-1.5 whitespace-nowrap rounded-xl px-2 py-2 font-fredoka lg:gap-2 lg:px-3 text-title font-medium transition-colors duration-150 ${
          open ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:bg-muted hover:text-foreground"
        }`}
      >
        <Plus className="icon-lg" />
        <span>New</span>
      </button>

      {open && (
        <>
          <button
            type="button"
            aria-hidden
            tabIndex={-1}
            onClick={() => setOpen(false)}
            className="fixed inset-0 z-40 cursor-default"
          />
          <div
            data-testid="create-menu"
            className="absolute left-0 top-full z-50 mt-2 w-56 overflow-hidden rounded-xl border-2 border-border bg-card shadow-xl"
          >
            {CREATE_OPTIONS.map(({ id, label: optLabel, Icon }) => (
              <button
                key={id}
                type="button"
                data-testid={`create-opt-${id}`}
                onClick={() => choose(id)}
                className="flex w-full items-center gap-3 border-b border-border/60 px-4 py-3 text-left font-fredoka text-body font-semibold text-foreground transition-colors last:border-0 hover:bg-muted"
              >
                <span className="flex h-8 w-8 items-center justify-center rounded-full bg-primary/15 text-primary">
                  <Icon className="icon-lg" />
                </span>
                {optLabel}
              </button>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
