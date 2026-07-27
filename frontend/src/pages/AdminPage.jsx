import { useState, useEffect, useCallback } from "react";
import { Navigate } from "react-router-dom";
import { ShieldCheck } from "lucide-react";
import api from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { TABS } from "./admin/shared";
import UsersTab from "./admin/UsersTab";
import ReportsTab from "./admin/ReportsTab";
import HolidaysTab from "./admin/HolidaysTab";
import DmcaTab from "./admin/DmcaTab";
import ContactTab from "./admin/ContactTab";
import BugTab from "./admin/BugTab";
import SecurityTab from "./admin/SecurityTab";
import SystemTab from "./admin/SystemTab";
import DependenciesTab from "./admin/DependenciesTab";
import LaunchTab from "./admin/LaunchTab";

const TAB_COMPONENTS = {
  users: UsersTab,
  reports: ReportsTab,
  holidays: HolidaysTab,
  dmca: DmcaTab,
  contact: ContactTab,
  bug: BugTab,
  security: SecurityTab,
  system: SystemTab,
  deps: DependenciesTab,
  launch: LaunchTab,
};

export default function AdminPage() {
  const { user } = useAuth();
  const [tab, setTab] = useState("users");
  const [counts, setCounts] = useState({});

  const loadCounts = useCallback(async () => {
    try {
      const { data } = await api.get("/admin/counts");
      setCounts(data || {});
    } catch {
      /* non-blocking */
    }
  }, []);

  // Refresh the tab badges on mount, on tab change, and whenever any tab poke
  // the count after an admin action (they dispatch "admin:refresh-counts").
  useEffect(() => {
    if (!user?.is_admin) return;
    loadCounts();
  }, [tab, user?.is_admin, loadCounts]);

  useEffect(() => {
    if (!user?.is_admin) return;
    const refresh = () => loadCounts();
    window.addEventListener("admin:refresh-counts", refresh);
    return () => window.removeEventListener("admin:refresh-counts", refresh);
  }, [user?.is_admin, loadCounts]);

  if (user && !user.is_admin) return <Navigate to="/home" replace />;

  const ActiveTab = TAB_COMPONENTS[tab];

  return (
    <div data-testid="admin-page">
      <div className="mb-3 flex items-center gap-3">
        <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary/15 text-primary">
          <ShieldCheck className="h-5 w-5" />
        </span>
        <h1 className="font-fredoka text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
          Admin
        </h1>
      </div>
      <p className="mb-8 max-w-2xl font-nunito text-base text-muted-foreground">
        Manage admin roles, and review DMCA takedown requests, contact messages, and bug reports.
        Admins automatically receive Pro privileges.
      </p>

      <div className="mb-6 flex flex-wrap gap-2">
        {TABS.map(({ id, label, Icon }) => (
          <button
            key={id}
            data-testid={`admin-tab-${id}`}
            onClick={() => setTab(id)}
            className={`relative flex items-center gap-2 rounded-xl border-2 px-4 py-2 font-fredoka text-sm font-semibold transition-colors ${
              tab === id ? "border-primary bg-primary text-primary-foreground" : "border-border bg-card text-muted-foreground hover:bg-muted"
            }`}
          >
            <Icon className="h-4 w-4" /> {label}
            {counts[id] > 0 && (
              <span
                data-testid={`admin-tab-badge-${id}`}
                className={`ml-0.5 inline-flex min-w-[1.25rem] items-center justify-center rounded-full px-1.5 py-0.5 text-xs font-bold leading-none ${
                  tab === id ? "bg-primary-foreground text-primary" : "bg-destructive text-white"
                }`}
              >
                {counts[id] > 99 ? "99+" : counts[id]}
              </span>
            )}
          </button>
        ))}
      </div>

      <ActiveTab />
    </div>
  );
}
