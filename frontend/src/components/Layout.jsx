import { useState, useEffect, useRef } from "react";
import { NavLink, useNavigate, useLocation, Outlet, Link } from "react-router-dom";
import { User, LogOut, Crown, Settings, LifeBuoy, ShieldCheck, ChevronDown, LogIn, UserPlus } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { useSettings } from "@/context/SettingsContext";
import { useSignupPrompt } from "@/context/SignupPromptContext";
import api from "@/lib/api";
import { CORE_LINKS } from "@/lib/nav";
import { markScrollTop } from "@/lib/scrollIntent";
import { LOGO_SRC } from "@/lib/appEnv";
import BackToTop from "@/components/BackToTop";
import DemoBanner from "@/components/DemoBanner";
import DemoTour from "@/components/DemoTour";
import WelcomeTour from "@/components/WelcomeTour";
import NotificationBell from "@/components/NotificationBell";
import PullToRefresh from "@/components/PullToRefresh";
import BottomTabBar from "@/components/BottomTabBar";
import { SocialLinks } from "@/components/SocialLinks";
import AutoAds from "@/components/AutoAds";
import ProNudge from "@/components/ProNudge";
import HolidayEffects from "@/components/HolidayEffects";
import HolidayBanner from "@/components/HolidayBanner";
import HolidayTableReminder from "@/components/HolidayTableReminder";
import {
  Drawer, DrawerContent, DrawerHeader, DrawerTitle,
} from "@/components/ui/drawer";
import { useIsMobile } from "@/hooks/useIsMobile";
import { useIsTouch } from "@/hooks/useIsTouch";
import {
  DropdownMenu,
  DropdownMenuTrigger,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuLabel,
} from "@/components/ui/dropdown-menu";

export default function Layout() {
  const { user, logout } = useAuth();
  const { fireThemeEvent } = useSettings();
  const { promptSignup } = useSignupPrompt();
  const logoTaps = useRef({ n: 0, t: 0 });

  // Hidden gesture: 7 quick logo taps unlocks the "Arcade Noir" secret theme.
  const handleLogoTap = () => {
    const now = Date.now();
    const s = logoTaps.current;
    s.n = now - s.t < 700 ? s.n + 1 : 1;
    s.t = now;
    if (s.n >= 7) {
      s.n = 0;
      fireThemeEvent?.("konami");
    }
  };
  const navigate = useNavigate();
  const location = useLocation();
  const isMobile = useIsMobile();
  const isTouch = useIsTouch();
  // Touch devices (incl. iPhone landscape, which is past the mobile width) use
  // the tap-friendly account Drawer — Radix dropdowns need two taps on touch.
  const useDrawerMenu = isMobile || isTouch;
  const isGuest = user?.is_guest;

  // Guests explore read-only; personal (write) destinations nudge to sign up
  // instead of navigating. Returns true if the click was intercepted.
  const GUEST_NUDGE = {
    "/profile": "Create a free account to build your own profile.",
    "/settings": "Create a free account to change your settings.",
  };
  const guestIntercept = (to) => {
    if (isGuest && GUEST_NUDGE[to]) {
      promptSignup(GUEST_NUDGE[to]);
      return true;
    }
    return false;
  };
  const [menuOpen, setMenuOpen] = useState(false);
  const [adminUnread, setAdminUnread] = useState(0);
  const headerRef = useRef(null);

  // Publish the live header height as --app-header-h so sticky sub-navs (Feed,
  // Garage, Discover, Map) always pin flush below it — including the taller
  // demo banner state — without hardcoding a pixel value.
  useEffect(() => {
    const el = headerRef.current;
    if (!el) return;
    const setH = () =>
      document.documentElement.style.setProperty("--app-header-h", `${el.offsetHeight}px`);
    setH();
    const ro = new ResizeObserver(setH);
    ro.observe(el);
    window.addEventListener("resize", setH);
    return () => {
      ro.disconnect();
      window.removeEventListener("resize", setH);
    };
  }, []);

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
    navigate("/home", { replace: true });
  };

  return (
    <div className="relative min-h-screen">
      <PullToRefresh />
      <DemoTour />
      <WelcomeTour />
      <header
        ref={headerRef}
        data-testid="app-header"
        className="sticky top-0 z-50 w-full border-b-2 border-border bg-card/90 backdrop-blur-xl"
      >
        <DemoBanner />
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3 sm:px-8">
          <Link to="/home" data-testid="header-logo-link" onClick={markScrollTop} className="flex items-center gap-2">
            <img
              src={LOGO_SRC}
              alt="PixelGarage"
              onClick={handleLogoTap}
              data-testid="header-logo-img"
              className="h-9 w-9 rounded-xl border-2 border-border object-cover"
            />
            <span className="font-fredoka text-lg font-bold tracking-tight text-foreground sm:text-xl">
              Pixel<span className="text-primary">Garage</span>
            </span>
          </Link>

          {/* Core destinations (desktop) */}
          <nav className="hidden items-center gap-1 md:flex">
            {CORE_LINKS.map(({ to, label, icon: Icon, testid }) => (
              <NavLink
                key={to}
                to={to}
                data-testid={testid}
                onClick={markScrollTop}
                className={({ isActive }) =>
                  `flex items-center gap-2 rounded-xl px-3 py-2 font-fredoka text-sm font-medium transition-colors duration-150 ${
                    isActive
                      ? "bg-primary text-primary-foreground"
                      : "text-muted-foreground hover:bg-muted hover:text-foreground"
                  }`
                }
              >
                <Icon className="h-5 w-5" />
                <span>{label}</span>
              </NavLink>
            ))}
          </nav>

          {/* Right cluster: Go Pro (desktop) + Bell + User menu */}
          <div className="flex items-center gap-2">
            <Link
              to="/pro"
              data-testid="nav-pro"
              onClick={markScrollTop}
              title={user?.is_pro ? "Pro active" : isGuest ? "See Pro perks" : "Upgrade to Pro"}
              className={`hidden items-center gap-1.5 rounded-xl border-2 border-b-4 px-3 py-2 font-fredoka text-sm font-semibold transition-transform duration-150 active:translate-y-1 active:border-b-2 lg:flex ${
                user?.is_pro
                  ? "border-primary/70 bg-primary text-primary-foreground"
                  : "border-border bg-card text-primary hover:bg-muted"
              }`}
            >
              <Crown className="h-4 w-4" />
              <span>{user?.is_pro ? "Pro" : isGuest ? "Pro perks" : "Go Pro"}</span>
            </Link>

            <NotificationBell />

            {useDrawerMenu ? (
              <Drawer open={menuOpen} onOpenChange={setMenuOpen}>
                <button
                  data-testid="user-menu-btn"
                  title="Account menu"
                  onClick={() => setMenuOpen(true)}
                  className="relative flex items-center gap-1 rounded-xl border-2 border-b-4 border-border bg-card py-1 pl-1 pr-1.5 text-foreground transition-transform duration-150 hover:bg-muted active:translate-y-1 active:border-b-2"
                >
                  {user?.picture ? (
                    <img src={user.picture} alt="" className="h-7 w-7 rounded-lg object-cover" />
                  ) : (
                    <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-primary/15 text-primary">
                      <User className="h-4 w-4" />
                    </span>
                  )}
                  <ChevronDown className="h-3.5 w-3.5 text-muted-foreground" />
                  {adminUnread > 0 && (
                    <span
                      data-testid="user-menu-admin-dot"
                      className="absolute -right-1 -top-1 h-3 w-3 rounded-full border-2 border-card bg-destructive"
                    />
                  )}
                </button>
                <DrawerContent data-no-ptr data-testid="user-menu" className="max-h-[85vh] font-fredoka">
                  <DrawerHeader className="px-4 pb-2 pt-0 text-left">
                    <DrawerTitle className="truncate text-base font-bold text-foreground">
                      {user?.name || "Driver"}
                    </DrawerTitle>
                    {user?.email && (
                      <span className="truncate font-nunito text-sm font-normal text-muted-foreground">
                        {user.email}
                      </span>
                    )}
                  </DrawerHeader>
                  <div data-no-ptr className="flex min-h-0 flex-1 flex-col gap-1 overflow-y-auto overscroll-contain px-3 pb-8">
                    {[
                      ...(isGuest
                        ? [
                            { to: "/login", testid: "nav-signin", Icon: LogIn, label: "Sign in", accent: true },
                            { to: "/login?mode=register", testid: "nav-signup", Icon: UserPlus, label: "Create account" },
                          ]
                        : [
                            { to: "/profile", testid: "nav-profile", Icon: User, label: "Profile" },
                            { to: "/settings", testid: "nav-settings", Icon: Settings, label: "Settings" },
                          ]),
                      { to: "/pro", testid: "m-nav-pro", Icon: Crown, label: user?.is_pro ? "Pro active" : isGuest ? "Pro perks" : "Go Pro", accent: true },
                      ...(user?.is_admin
                        ? [{ to: "/admin", testid: "nav-admin", Icon: ShieldCheck, label: "Admin", badge: adminUnread }]
                        : []),
                      { to: "/support", testid: "nav-support", Icon: LifeBuoy, label: "Support" },
                    ].map((it) => (
                      <button
                        key={it.to}
                        data-testid={it.testid}
                        onClick={() => {
                          setMenuOpen(false);
                          if (guestIntercept(it.to)) return;
                          markScrollTop();
                          navigate(it.to);
                        }}
                        className={`flex items-center gap-3 rounded-xl px-3 py-3 text-left text-base font-semibold transition-colors hover:bg-muted ${
                          it.accent ? "text-primary" : "text-foreground"
                        }`}
                      >
                        <it.Icon className="h-5 w-5" /> {it.label}
                        {it.badge > 0 && (
                          <span
                            data-testid="nav-admin-badge"
                            className="ml-auto flex h-5 min-w-[1.25rem] items-center justify-center rounded-full bg-destructive px-1 font-fredoka text-xs font-bold text-destructive-foreground"
                          >
                            {it.badge > 99 ? "99+" : it.badge}
                          </span>
                        )}
                      </button>
                    ))}
                    {!isGuest && (
                      <>
                        <div className="my-1 border-t-2 border-border" />
                        <button
                          data-testid="logout-btn"
                          onClick={() => {
                            setMenuOpen(false);
                            handleLogout();
                          }}
                          className="flex items-center gap-3 rounded-xl px-3 py-3 text-left text-base font-semibold text-destructive transition-colors hover:bg-destructive/10"
                        >
                          <LogOut className="h-5 w-5" /> Log out
                        </button>
                      </>
                    )}
                  </div>
                </DrawerContent>
              </Drawer>
            ) : (
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <button
                  data-testid="user-menu-btn"
                  title="Account menu"
                  className="relative flex items-center gap-1 rounded-xl border-2 border-b-4 border-border bg-card py-1 pl-1 pr-1.5 text-foreground transition-transform duration-150 hover:bg-muted active:translate-y-1 active:border-b-2"
                >
                  {user?.picture ? (
                    <img src={user.picture} alt="" className="h-7 w-7 rounded-lg object-cover" />
                  ) : (
                    <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-primary/15 text-primary">
                      <User className="h-4 w-4" />
                    </span>
                  )}
                  <ChevronDown className="h-3.5 w-3.5 text-muted-foreground" />
                  {adminUnread > 0 && (
                    <span
                      data-testid="user-menu-admin-dot"
                      className="absolute -right-1 -top-1 h-3 w-3 rounded-full border-2 border-card bg-destructive"
                    />
                  )}
                </button>
              </DropdownMenuTrigger>
              <DropdownMenuContent
                align="end"
                data-testid="user-menu"
                className="w-56 rounded-xl border-2 border-border bg-card font-fredoka"
              >
                <DropdownMenuLabel className="flex flex-col">
                  <span className="truncate text-sm font-bold text-foreground">
                    {user?.name || "Driver"}
                  </span>
                  {user?.email && (
                    <span className="truncate font-nunito text-xs font-normal text-muted-foreground">
                      {user.email}
                    </span>
                  )}
                </DropdownMenuLabel>
                <DropdownMenuSeparator />
                {isGuest ? (
                  <>
                    <DropdownMenuItem asChild>
                      <Link
                        to="/login"
                        data-testid="nav-signin"
                        onClick={markScrollTop}
                        className="flex cursor-pointer items-center gap-2.5 font-semibold text-primary"
                      >
                        <LogIn className="h-4 w-4" /> Sign in
                      </Link>
                    </DropdownMenuItem>
                    <DropdownMenuItem asChild>
                      <Link
                        to="/login?mode=register"
                        data-testid="nav-signup"
                        onClick={markScrollTop}
                        className="flex cursor-pointer items-center gap-2.5 font-medium"
                      >
                        <UserPlus className="h-4 w-4" /> Create account
                      </Link>
                    </DropdownMenuItem>
                  </>
                ) : (
                  <>
                    <DropdownMenuItem asChild>
                      <NavLink
                        to="/profile"
                        data-testid="nav-profile"
                        onClick={markScrollTop}
                        className="flex cursor-pointer items-center gap-2.5 font-medium"
                      >
                        <User className="h-4 w-4" /> Profile
                      </NavLink>
                    </DropdownMenuItem>
                    <DropdownMenuItem asChild>
                      <NavLink
                        to="/settings"
                        data-testid="nav-settings"
                        onClick={markScrollTop}
                        className="flex cursor-pointer items-center gap-2.5 font-medium"
                      >
                        <Settings className="h-4 w-4" /> Settings
                      </NavLink>
                    </DropdownMenuItem>
                  </>
                )}
                <DropdownMenuItem asChild>
                  <Link
                    to="/pro"
                    data-testid="m-nav-pro"
                    onClick={markScrollTop}
                    className="flex cursor-pointer items-center gap-2.5 font-semibold text-primary"
                  >
                    <Crown className="h-4 w-4" /> {user?.is_pro ? "Pro active" : isGuest ? "Pro perks" : "Go Pro"}
                  </Link>
                </DropdownMenuItem>
                {user?.is_admin && (
                  <DropdownMenuItem asChild>
                    <NavLink
                      to="/admin"
                      data-testid="nav-admin"
                      onClick={markScrollTop}
                      className="flex cursor-pointer items-center gap-2.5 font-medium"
                    >
                      <ShieldCheck className="h-4 w-4" /> Admin
                      {adminUnread > 0 && (
                        <span
                          data-testid="nav-admin-badge"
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
                    to="/support"
                    data-testid="nav-support"
                    onClick={markScrollTop}
                    className="flex cursor-pointer items-center gap-2.5 font-medium"
                  >
                    <LifeBuoy className="h-4 w-4" /> Support
                  </NavLink>
                </DropdownMenuItem>
                <DropdownMenuSeparator />
                {!isGuest && (
                  <DropdownMenuItem
                    data-testid="logout-btn"
                    onSelect={handleLogout}
                    className="flex cursor-pointer items-center gap-2.5 font-medium text-destructive focus:text-destructive"
                  >
                    <LogOut className="h-4 w-4" /> Log out
                  </DropdownMenuItem>
                )}
              </DropdownMenuContent>
            </DropdownMenu>
            )}
          </div>
        </div>
      </header>

      <main className="relative z-10 mx-auto max-w-6xl px-4 pb-28 pt-10 sm:px-8 md:pb-24">
        <HolidayTableReminder />
        <HolidayBanner />
        <ProNudge />
        <Outlet />
      </main>

      <footer className="relative z-10 border-t-2 border-border py-6 pb-32 text-center font-vt323 text-base uppercase tracking-widest text-muted-foreground md:pb-6">
        <SocialLinks className="mb-5" />
        Recognition and sprite generation powered by Gemini Vision + Nano Banana
        <span className="mt-2 block px-4 text-xs normal-case tracking-normal">
          Sprites are original, transformative pixel-art fan art for personal collections — not official
          merchandise, and not affiliated with any manufacturer or brand.{" "}
          <Link to="/support" onClick={markScrollTop} className="font-semibold text-primary hover:underline">
            Support &amp; copyright
          </Link>
          {" · "}
          <Link to="/privacy" onClick={markScrollTop} className="font-semibold text-primary hover:underline" data-testid="footer-privacy-link">
            Privacy Policy
          </Link>
          {" · "}
          <Link to="/terms" onClick={markScrollTop} className="font-semibold text-primary hover:underline" data-testid="footer-terms-link">
            Terms
          </Link>
          {" · "}
          <Link to="/refund" onClick={markScrollTop} className="font-semibold text-primary hover:underline" data-testid="footer-refund-link">
            Refunds
          </Link>
        </span>
      </footer>

      <BackToTop />
      <AutoAds />
      <BottomTabBar />
      <HolidayEffects />
    </div>
  );
}
