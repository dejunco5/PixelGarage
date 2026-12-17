import { useState, useEffect, useCallback } from "react";
import { Navigate, useSearchParams } from "react-router-dom";
import { ShieldCheck } from "lucide-react";
import api from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import PageHeader from "@/components/PageHeader";
import { TAB_GROUPS, LEGACY_TAB_MAP } from "./admin/shared";
import OverviewTab from "./admin/OverviewTab";
import UsersTab from "./admin/UsersTab";
import ReportsTab from "./admin/ReportsTab";
import LandmarkSuggestionsTab from "./admin/LandmarkSuggestionsTab";
import InboxTab from "./admin/InboxTab";
import HolidaysTab from "./admin/HolidaysTab";
import NewsSourcesTab from "./admin/NewsSourcesTab";
import SecurityTab from "./admin/SecurityTab";
import SystemTab from "./admin/SystemTab";
import DependenciesTab from "./admin/DependenciesTab";
import WhatsNewTab from "./admin/WhatsNewTab";

const TAB_COMPONENTS = {
  overview: OverviewTab,
  users: UsersTab,
  reports: ReportsTab,
  landmarks: LandmarkSuggestionsTab,
  inbox: InboxTab,
  holidays: HolidaysTab,
  "news-sources": NewsSourcesTab,
  security: SecurityTab,
  system: SystemTab,
  deps: DependenciesTab,
  "whats-new": WhatsNewTab,
};

const VALID_TAB_IDS = new Set(TAB_GROUPS.flatMap((g) => g.tabs.map((t) => t.id)));

function resolveTabId(raw) {
  if (!raw) return "overview";
  const mapped = LEGACY_TAB_MAP[raw] || raw;
  return VALID_TAB_IDS.has(mapped) ? mapped : "overview";
}

export default function AdminPage() {
  const { user } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();
  const [tab, setTabState] = useState(() => resolveTabId(searchParams.get("tab")));
  const [counts, setCounts] = useState({});

  const setTab = useCallback((id) => {
    setTabState(id);
    setSearchParams((params) => {
      params.set("tab", id);
      return params;
    }, { replace: true });
  }, [setSearchParams]);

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
  // Merged DMCA/Messages/Bug badge — /admin/counts still returns the three
  // original keys, just summed here for the combined Inbox tab.
  const badgeCounts = { ...counts, inbox: (counts.dmca || 0) + (counts.contact || 0) + (counts.bug || 0) + (counts.appeal || 0) };

  return (
    <div data-testid="admin-page">
      <PageHeader
        icon={ShieldCheck}
        title="Admin"
        subtitle="Manage admin roles, and review DMCA takedown requests, contact messages, and bug reports."
        testid="admin-header"
      />

      <div className="mb-6 flex flex-col gap-3">
        {TAB_GROUPS.map((group, gi) => (
          <div key={group.label || `pinned-${gi}`} className="flex flex-wrap items-center gap-2">
            {group.label && (
              <span className="mr-1 font-data text-fine text-muted-foreground">
                {group.label}
              </span>
            )}
            {group.tabs.map(({ id, label, Icon }) => (
              <button
                key={id}
                data-testid={`admin-tab-${id}`}
                onClick={() => setTab(id)}
                className={`pill-cozy relative${tab === id ? " is-on" : ""}`}
              >
                <Icon className="icon-md" /> {label}
                {badgeCounts[id] > 0 && (
                  <span
                    data-testid={`admin-tab-badge-${id}`}
                    className={`ml-0.5 inline-flex min-w-[1.25rem] items-center justify-center rounded-full px-1.5 py-0.5 font-data text-detail leading-none ${
                      tab === id ? "bg-primary-foreground text-primary" : "bg-destructive text-destructive-foreground"
                    }`}
                  >
                    {badgeCounts[id] > 99 ? "99+" : badgeCounts[id]}
                  </span>
                )}
              </button>
            ))}
          </div>
        ))}
      </div>

      <ActiveTab onNavigate={setTab} />
    </div>
  );
}
