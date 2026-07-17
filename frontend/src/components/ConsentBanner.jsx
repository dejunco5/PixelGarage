import { useState, useEffect } from "react";
import { Link } from "react-router-dom";
import { Cookie } from "lucide-react";
import { useAuth } from "@/context/AuthContext";

export default function ConsentBanner() {
  const { user } = useAuth();
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    if (!localStorage.getItem("pg-consent")) setVisible(true);
  }, []);

  const accept = () => {
    localStorage.setItem("pg-consent", "accepted");
    setVisible(false);
  };

  if (!visible) return null;

  // On mobile, lift above the bottom tab bar only when it's present (logged in).
  const mobileBottom = user && !user.is_guest ? "bottom-20" : "bottom-4";

  return (
    <div
      data-testid="consent-banner"
      className={`fixed inset-x-3 z-[1000] mx-auto max-w-3xl ${mobileBottom} md:bottom-6`}
    >
      <div className="card-cozy flex flex-col items-center gap-3 p-4 sm:flex-row sm:justify-between">
        <div className="flex items-start gap-3">
          <Cookie className="mt-0.5 h-5 w-5 flex-shrink-0 text-primary" />
          <p className="font-nunito text-sm text-foreground">
            We use cookies for sign-in and to show ads that help keep PixelGarage
            running.{" "}
            <Link to="/privacy" className="font-semibold text-primary underline">
              Privacy Policy
            </Link>
            .
          </p>
        </div>
        <button
          data-testid="consent-accept"
          onClick={accept}
          className="btn-primary-cozy shrink-0 px-5 py-2.5 text-sm"
        >
          Got it
        </button>
      </div>
    </div>
  );
}
