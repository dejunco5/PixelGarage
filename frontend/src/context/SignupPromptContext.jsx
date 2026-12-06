import { createContext, useContext, useState, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import ResponsiveModal from "@/components/ResponsiveModal";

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
        title="Join PixelGarage"
        description={message}
      >
        <div className="flex flex-col items-center gap-4 pt-1 text-center">
          <img
            src="/mascot-car.png"
            alt=""
            className="h-24 w-24 object-contain [image-rendering:pixelated]"
          />
          <button
            data-testid="signup-prompt-create"
            onClick={goSignup}
            className="btn-primary-cozy w-full px-6 py-3"
          >
            Create free account
          </button>
          <button
            data-testid="signup-prompt-dismiss"
            onClick={() => setOpen(false)}
            className="btn-ghost-cozy w-full px-6 py-2 text-sm"
          >
            Keep exploring
          </button>
        </div>
      </ResponsiveModal>
    </SignupPromptContext.Provider>
  );
}
