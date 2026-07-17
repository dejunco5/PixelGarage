import { useState, useEffect } from "react";
import { NavLink, useNavigate, useLocation, Outlet, Link } from "react-router-dom";
import { ScanLine, Warehouse, User, LogOut, Map, Rss, Crown, Menu, Route, Settings, LifeBuoy, ShieldAlert } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import api from "@/lib/api";
import DemoBanner from "@/components/DemoBanner";
import DemoTour from "@/components/DemoTour";
import NotificationBell from "@/components/NotificationBell";
import PullToRefresh from "@/components/PullToRefresh";
import {
  DropdownMenu,
  DropdownMenuTrigger,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
} from "@/components/ui/dropdown-menu";

const links = [
  { to: "/scan", label: "Scan", icon: ScanLine, testid: "nav-scan" },
  { to: "/routes", label: "Record", icon: Route, testid: "nav-routes" },
  { to: "/feed", label: "Community", icon: Rss, testid: "nav-feed" },
  { to: "/map", label: "Map", icon: Map, testid: "nav-map" },
  { to: "/garage", label: "Garage", icon: Warehouse, testid: "nav-garage" },
  { to: "/profile", label: "Profile", icon: User, testid: "nav-profile" },
  { to: "/settings", label: "Settings", icon: Settings, testid: "nav-settings" },
];

const supportLink = { to: "/support", label: "Support", icon: LifeBuoy, testid: "nav-support" };
const adminLink = { to: "/admin", label: "Admin", icon: ShieldAlert, testid: "nav-admin" };

// Profile shows the driver's avatar (falls back to the generic icon).
function LinkIcon({ to, Icon, picture, size = "h-4 w-4" }) {
  if (to === "/profile" && picture) {
    return <img src={picture} alt="" className={`${size} rounded-full object-cover`} />;
  }
  return <Icon className={size} />;
}

export default function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [adminUnread, setAdminUnread] = useState(0);

  useEffect(() => {
    if (!user?.is_admin) return;
    const fetchCounts = () =>
      api
        .get("/admin/counts")
        .then(({ data }) => setAdminUnread(data.total || 0))
        .catch(() => {});
    fetchCounts();
    window.addEventListener("admin:refresh-counts", fetchCounts);
    return () => window.removeEventListener("admin:refresh-counts", fetchCounts);
  }, [user?.is_admin, location.pathname]);

  const handleLogout = async () => {
    await logout();
    navigate("/login", { replace: true });
  };

  return (
    <div className="relative min-h-screen">
      <PullToRefresh />
      <DemoTour />
      <header
        data-testid="app-header"
        className="sticky top-0 z-50 w-full border-b-2 border-border bg-card/90 backdrop-blur-xl"
      >
        <DemoBanner />
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3 sm:px-8">
          <Link to="/home" data-testid="header-logo-link" className="flex items-center gap-2">
            <img
              src="/logo-header.png"
              alt="PixelGarage"
              className="h-9 w-9 rounded-xl border-2 border-border object-cover"
            />
            <span className="font-fredoka text-lg font-bold tracking-tight text-foreground sm:text-xl">
              Pixel<span className="text-primary">Garage</span>
            </span>
          </Link>

          <nav className="hidden items-center gap-1 md:flex lg:gap-1.5">
            {links.map(({ to, label, icon: Icon, testid }) => (
              <NavLink
                key={to}
                to={to}
                data-testid={testid}
                className={({ isActive }) =>
                  `flex items-center gap-2 rounded-xl px-2.5 py-2 font-fredoka text-sm font-medium transition-colors duration-150 lg:px-3 ${
                    isActive
                      ? "bg-primary text-primary-foreground"
                      : "text-muted-foreground hover:bg-muted hover:text-foreground"
                  }`
                }
              >
                <LinkIcon to={to} Icon={Icon} picture={user?.picture} size="h-5 w-5" />
                <span className="hidden lg:inline">{label}</span>
              </NavLink>
            ))}
            {user?.is_admin && (
              <NavLink
                to={adminLink.to}
                data-testid={adminLink.testid}
                className={({ isActive }) =>
                  `flex items-center gap-2 rounded-xl px-2.5 py-2 font-fredoka text-sm font-medium transition-colors duration-150 lg:px-3 ${
                    isActive
                      ? "bg-primary text-primary-foreground"
                      : "text-muted-foreground hover:bg-muted hover:text-foreground"
                  }`
                }
              >
                <adminLink.icon className="h-5 w-5" />
                <span className="hidden lg:inline">{adminLink.label}</span>
                {adminUnread > 0 && (
                  <span
                    data-testid="nav-admin-badge"
                    className="flex h-5 min-w-[1.25rem] items-center justify-center rounded-full bg-destructive px-1 font-fredoka text-xs font-bold text-destructive-foreground"
                  >
                    {adminUnread > 99 ? "99+" : adminUnread}
                  </span>
                )}
              </NavLink>
            )}
            <NavLink
              to={supportLink.to}
              data-testid={supportLink.testid}
              className={({ isActive }) =>
                `flex items-center gap-2 rounded-xl px-2.5 py-2 font-fredoka text-sm font-medium transition-colors duration-150 lg:px-3 ${
                  isActive
                    ? "bg-primary text-primary-foreground"
                    : "text-muted-foreground hover:bg-muted hover:text-foreground"
                }`
              }
            >
              <supportLink.icon className="h-5 w-5" />
              <span className="hidden lg:inline">{supportLink.label}</span>
            </NavLink>
          </nav>

          <div className="flex items-center gap-2">
            <NotificationBell />
            <Link
              to="/pro"
              data-testid="nav-pro"
              title={user?.is_pro ? "Pro active" : "Upgrade to Pro"}
              className={`hidden items-center gap-1.5 rounded-xl border-2 border-b-4 px-3 py-2 font-fredoka text-sm font-semibold transition-transform duration-150 active:translate-y-1 active:border-b-2 md:flex ${
                user?.is_pro
                  ? "border-primary/70 bg-primary text-primary-foreground"
                  : "border-border bg-card text-primary hover:bg-muted"
              }`}
            >
              <Crown className="h-4 w-4" />
              <span className="hidden sm:inline">{user?.is_pro ? "Pro" : "Go Pro"}</span>
            </Link>
            <span className="hidden font-nunito text-sm font-semibold text-muted-foreground lg:inline">
              {user?.name || user?.email}
            </span>
            <button
              data-testid="logout-btn"
              onClick={handleLogout}
              title="Log out"
              className="hidden h-9 w-9 items-center justify-center rounded-xl border-2 border-b-4 border-border bg-card text-foreground transition-transform duration-150 hover:bg-destructive hover:text-destructive-foreground active:translate-y-1 active:border-b-2 md:flex"
            >
              <LogOut className="h-4 w-4" />
            </button>

            {/* Mobile hamburger menu */}
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <button
                  data-testid="mobile-menu-btn"
                  title="Menu"
                  className="flex h-9 w-9 items-center justify-center rounded-xl border-2 border-b-4 border-border bg-card text-foreground transition-transform duration-150 hover:bg-muted active:translate-y-1 active:border-b-2 md:hidden"
                >
                  <Menu className="h-4 w-4" />
                </button>
              </DropdownMenuTrigger>
              <DropdownMenuContent
                align="end"
                data-testid="mobile-menu"
                className="w-52 rounded-xl border-2 border-border font-fredoka"
              >
                {links.map(({ to, label, icon: Icon, testid }) => (
                  <DropdownMenuItem key={to} asChild>
                    <NavLink
                      to={to}
                      data-testid={`m-${testid}`}
                      className="flex cursor-pointer items-center gap-2.5 font-medium"
                    >
                      <LinkIcon to={to} Icon={Icon} picture={user?.picture} /> {label}
                    </NavLink>
                  </DropdownMenuItem>
                ))}
                <DropdownMenuSeparator />
                <DropdownMenuItem asChild>
                  <Link
                    to="/pro"
                    data-testid="m-nav-pro"
                    className="flex cursor-pointer items-center gap-2.5 font-semibold text-primary"
                  >
                    <Crown className="h-4 w-4" /> {user?.is_pro ? "Pro active" : "Go Pro"}
                  </Link>
                </DropdownMenuItem>
                <DropdownMenuItem
                  data-testid="m-logout-btn"
                  onSelect={handleLogout}
                  className="flex cursor-pointer items-center gap-2.5 font-medium text-destructive focus:text-destructive"
                >
                  <LogOut className="h-4 w-4" /> Log out
                </DropdownMenuItem>
                <DropdownMenuSeparator />
                {user?.is_admin && (
                  <DropdownMenuItem asChild>
                    <NavLink
                      to={adminLink.to}
                      data-testid={`m-${adminLink.testid}`}
                      className="flex cursor-pointer items-center gap-2.5 font-medium"
                    >
                      <adminLink.icon className="h-4 w-4" /> {adminLink.label}
                      {adminUnread > 0 && (
                        <span
                          data-testid="m-nav-admin-badge"
                          className="ml-auto flex h-5 min-w-[1.25rem] items-center justify-center rounded-full bg-destructive px-1 font-fredoka text-xs font-bold text-destructive-foreground"
                        >
                          {adminUnread > 99 ? "99+" : adminUnread}
                        </span>
                      )}
                    </NavLink>
                  </DropdownMenuItem>
                )}
                <DropdownMenuItem asChild>
                  <NavLink
                    to={supportLink.to}
                    data-testid={`m-${supportLink.testid}`}
                    className="flex cursor-pointer items-center gap-2.5 font-medium"
                  >
                    <supportLink.icon className="h-4 w-4" /> {supportLink.label}
                  </NavLink>
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          </div>
        </div>
      </header>

      <main className="relative z-10 mx-auto max-w-6xl px-4 pb-24 pt-10 sm:px-8">
        <Outlet />
      </main>

      <footer className="relative z-10 border-t-2 border-border py-6 text-center font-vt323 text-base uppercase tracking-widest text-muted-foreground">
        Recognition and sprite generation powered by Gemini Vision + Nano Banana
        <span className="mt-2 block px-4 text-xs normal-case tracking-normal">
          Sprites are original, transformative pixel-art fan art for personal collections — not official
          merchandise, and not affiliated with any manufacturer or brand.{" "}
          <Link to="/support" className="font-semibold text-primary hover:underline">
            Support &amp; copyright
          </Link>
        </span>
      </footer>
    </div>
  );
}
