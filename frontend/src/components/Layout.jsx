import { NavLink, useNavigate, Outlet } from "react-router-dom";
import { Gauge, ScanLine, Warehouse, User, LogOut, Map, Rss } from "lucide-react";
import { useAuth } from "@/context/AuthContext";

const links = [
  { to: "/scan", label: "Scan", icon: ScanLine, testid: "nav-scan" },
  { to: "/garage", label: "Garage", icon: Warehouse, testid: "nav-garage" },
  { to: "/feed", label: "Feed", icon: Rss, testid: "nav-feed" },
  { to: "/map", label: "Map", icon: Map, testid: "nav-map" },
  { to: "/profile", label: "Profile", icon: User, testid: "nav-profile" },
];

export default function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate("/login", { replace: true });
  };

  return (
    <div className="grain relative min-h-screen bg-[#050505]">
      <header
        data-testid="app-header"
        className="sticky top-0 z-50 border-b border-cyan-400/20 bg-black/60 backdrop-blur-xl"
      >
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3 sm:px-8">
          <div className="flex items-center gap-2">
            <Gauge className="h-6 w-6 text-cyan-400 drop-shadow-[0_0_8px_rgba(0,255,255,0.6)]" />
            <span className="font-display text-base font-black tracking-tighter sm:text-lg">
              PIXEL<span className="text-cyan-400">GARAGE</span>
            </span>
          </div>

          <nav className="flex items-center gap-1 sm:gap-2">
            {links.map(({ to, label, icon: Icon, testid }) => (
              <NavLink
                key={to}
                to={to}
                data-testid={testid}
                className={({ isActive }) =>
                  `flex items-center gap-2 border px-3 py-2 font-mono text-xs uppercase tracking-[0.12em] transition-colors duration-150 ${
                    isActive
                      ? "border-cyan-400 bg-cyan-400 text-black"
                      : "border-transparent text-[#A0AAB2] hover:border-cyan-400/40 hover:text-cyan-400"
                  }`
                }
              >
                <Icon className="h-4 w-4" />
                <span className="hidden sm:inline">{label}</span>
              </NavLink>
            ))}
          </nav>

          <div className="flex items-center gap-3">
            <span className="hidden font-mono text-xs text-[#A0AAB2] md:inline">
              {user?.name || user?.email}
            </span>
            {user?.picture ? (
              <img
                src={user.picture}
                alt="avatar"
                className="h-8 w-8 border border-cyan-400/40 object-cover"
              />
            ) : null}
            <button
              data-testid="logout-btn"
              onClick={handleLogout}
              title="Log out"
              className="border border-[#ff00ff]/40 p-2 text-[#ff00ff] transition-colors duration-150 hover:bg-[#ff00ff] hover:text-black"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        </div>
      </header>

      <main className="relative z-10 mx-auto max-w-6xl px-4 pb-24 pt-10 sm:px-8">
        <Outlet />
      </main>

      <footer className="relative z-10 border-t border-cyan-400/10 py-6 text-center font-mono text-xs uppercase tracking-[0.2em] text-[#4A5568]">
        pixelgarage // gemini vision + nano banana
      </footer>
    </div>
  );
}
