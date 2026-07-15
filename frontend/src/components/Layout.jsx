import { NavLink, useNavigate, Outlet, Link } from "react-router-dom";
import { Gauge, ScanLine, Warehouse, User, LogOut, Map, Rss, Sun, Moon, Crown } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { useTheme } from "@/context/ThemeContext";

const links = [
  { to: "/scan", label: "Scan", icon: ScanLine, testid: "nav-scan" },
  { to: "/garage", label: "Garage", icon: Warehouse, testid: "nav-garage" },
  { to: "/feed", label: "Feed", icon: Rss, testid: "nav-feed" },
  { to: "/map", label: "Map", icon: Map, testid: "nav-map" },
  { to: "/profile", label: "Profile", icon: User, testid: "nav-profile" },
];

export default function Layout() {
  const { user, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate("/login", { replace: true });
  };

  return (
    <div className="relative min-h-screen">
      <header
        data-testid="app-header"
        className="sticky top-0 z-50 w-full border-b-2 border-border bg-card/90 backdrop-blur-xl"
      >
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3 sm:px-8">
          <div className="flex items-center gap-2">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-primary text-primary-foreground">
              <Gauge className="h-5 w-5" />
            </span>
            <span className="font-fredoka text-lg font-bold tracking-tight text-foreground sm:text-xl">
              Pixel<span className="text-primary">Garage</span>
            </span>
          </div>

          <nav className="flex items-center gap-1 sm:gap-1.5">
            {links.map(({ to, label, icon: Icon, testid }) => (
              <NavLink
                key={to}
                to={to}
                data-testid={testid}
                className={({ isActive }) =>
                  `flex items-center gap-2 rounded-xl px-3 py-2 font-fredoka text-sm font-medium transition-colors duration-150 ${
                    isActive
                      ? "bg-primary text-primary-foreground"
                      : "text-muted-foreground hover:bg-muted hover:text-foreground"
                  }`
                }
              >
                <Icon className="h-4 w-4" />
                <span className="hidden md:inline">{label}</span>
              </NavLink>
            ))}
          </nav>

          <div className="flex items-center gap-2">
            <Link
              to="/pro"
              data-testid="nav-pro"
              title={user?.is_pro ? "Pro active" : "Upgrade to Pro"}
              className={`flex items-center gap-1.5 rounded-xl border-2 border-b-4 px-3 py-2 font-fredoka text-sm font-semibold transition-transform duration-150 active:translate-y-1 active:border-b-2 ${
                user?.is_pro
                  ? "border-primary/70 bg-primary text-primary-foreground"
                  : "border-border bg-card text-primary hover:bg-muted"
              }`}
            >
              <Crown className="h-4 w-4" />
              <span className="hidden sm:inline">{user?.is_pro ? "Pro" : "Go Pro"}</span>
            </Link>
            <button
              data-testid="theme-toggle"
              onClick={toggleTheme}
              title="Toggle theme"
              className="flex h-9 w-9 items-center justify-center rounded-xl border-2 border-b-4 border-border bg-card text-foreground transition-transform duration-150 hover:bg-muted active:translate-y-1 active:border-b-2"
            >
              {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
            {user?.picture ? (
              <img
                src={user.picture}
                alt="avatar"
                className="h-9 w-9 rounded-xl border-2 border-border object-cover"
              />
            ) : null}
            <span className="hidden font-nunito text-sm font-semibold text-muted-foreground lg:inline">
              {user?.name || user?.email}
            </span>
            <button
              data-testid="logout-btn"
              onClick={handleLogout}
              title="Log out"
              className="flex h-9 w-9 items-center justify-center rounded-xl border-2 border-b-4 border-border bg-card text-foreground transition-transform duration-150 hover:bg-destructive hover:text-destructive-foreground active:translate-y-1 active:border-b-2"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        </div>
      </header>

      <main className="relative z-10 mx-auto max-w-6xl px-4 pb-24 pt-10 sm:px-8">
        <Outlet />
      </main>

      <footer className="relative z-10 border-t-2 border-border py-6 text-center font-vt323 text-base uppercase tracking-widest text-muted-foreground">
        Recognition and sprite generation powered by Gemini Vision + Nano Banana
      </footer>
    </div>
  );
}
