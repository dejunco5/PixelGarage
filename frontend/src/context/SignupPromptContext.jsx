import { createContext, useContext, useState, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { Warehouse, Palette, Trophy, Route, Users } from "lucide-react";
import ResponsiveModal from "@/components/ResponsiveModal";
import { LOOK_COUNT } from "@/components/StylePicker";

// A function so LOOK_COUNT is read at render (StylePicker → WeeklyChallenge → this module is an import cycle).
const benefits = () => [
  { Icon: Warehouse, text: "Your own garage of real spots" },
  { Icon: Palette, text: `AI artwork in ${LOOK_COUNT} looks` },
  { Icon: Trophy, text: "Badges, quests and leaderboards" },
  { Icon: Route, text: "Save driving routes and join events" },
  { Icon: Users, text: "Share with the community" },
];

const SignupPromptContext = createContext(null);

export const useSignupPrompt = () => useContext(SignupPromptContext);

// A single, consistent "create a free account" modal used to intercept any
// write action a guest attempts — replacing scattered inline nudges/toasts.
export function SignupPromptProvider({ children }) {
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const [message, setMessage] = useState("");

  const promptSignup = useCallback((msg = "Create a free account to use this feature — it's free.") => {
    setMessage(msg);
    setOpen(true);
  }, []);

  const goSignup = () => {
    setOpen(false);
    // Let the modal close before routing so /login never flashes behind it.
    setTimeout(() => navigate("/login?mode=register"), 200);
  };

  return (
    <SignupPromptContext.Provider value={{ promptSignup }}>
      {children}
      <ResponsiveModal
        open={open}
        onOpenChange={setOpen}
        testid="signup-prompt-modal"
        title="Join Art Garage"
        description={message}
      >
        <div className="flex flex-col items-center gap-4 pt-1 text-center">
          <img
            src="/mascot-car.png"
            alt=""
            className="h-24 w-24 object-contain"
          />
          <ul data-testid="signup-prompt-benefits" className="grid w-full gap-2 text-left">
            {benefits().map(({ Icon, text }) => (
              <li key={text} className="flex items-center gap-3 rounded-xl border-2 border-border bg-card px-3 py-2 font-nunito text-body text-foreground">
                <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-muted text-foreground">
                  <Icon className="icon-md" />
                </span>
                {text}
              </li>
            ))}
          </ul>
          <button
            data-testid="signup-prompt-create"
            onClick={goSignup}
            className="btn-primary-cozy btn-md w-full"
          >
            Create free account
          </button>
          <button
            data-testid="signup-prompt-dismiss"
            onClick={() => setOpen(false)}
            className="btn-ghost-cozy btn-md w-full"
          >
            Keep exploring
          </button>
        </div>
      </ResponsiveModal>
    </SignupPromptContext.Provider>
  );
}
