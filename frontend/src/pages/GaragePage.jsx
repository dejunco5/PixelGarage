import { useState, useEffect, useCallback, useMemo } from "react";
import { toast } from "sonner";
import {
  Warehouse, Loader2, ScanLine, ArrowUpDown,
  Car, Bike, Truck, Bus, Plane, Ship, Tractor, TrainFront, Caravan, Layers,
} from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import api from "@/lib/api";
import Gallery from "@/components/Gallery";
import VehicleInfoOverlay from "@/components/VehicleInfoOverlay";
import { useAuth } from "@/context/AuthContext";

const TYPE_ICONS = {
  Car, Motorcycle: Bike, Truck, Bus, Van: Caravan, Airplane: Plane,
  Helicopter: Plane, Train: TrainFront, Boat: Ship, Tractor, Other: Layers,
};

const SORTS = [
  { id: "newest", label: "Newest" },
  { id: "oldest", label: "Oldest" },
  { id: "make", label: "Make A–Z" },
  { id: "type", label: "Type A–Z" },
];

export default function GaragePage() {
  const [items, setItems] = useState(null);
  const [filterType, setFilterType] = useState("all");
  const [sortBy, setSortBy] = useState("newest");
  const [openId, setOpenId] = useState(null);
  const { setUser } = useAuth();
  const navigate = useNavigate();

  const load = useCallback(async () => {
    try {
      const { data } = await api.get("/garage");
      setItems(data);
    } catch (err) {
      if (err.response?.status === 401) {
        setUser(false);
        navigate("/login", { replace: true });
        return;
      }
      setItems([]);
    }
  }, [navigate, setUser]);

  useEffect(() => {
    load();
  }, [load]);

  const handleDelete = async (id) => {
    try {
      await api.delete(`/garage/${id}`);
      setItems((h) => h.filter((r) => r.id !== id));
      toast.success("Removed from your garage");
    } catch {
      toast.error("Delete failed");
    }
  };

  const types = useMemo(() => {
    if (!items) return [];
    const counts = {};
    items.forEach((r) => {
      const t = r.vehicle_type || "Car";
      counts[t] = (counts[t] || 0) + 1;
    });
    return Object.entries(counts).sort((a, b) => b[1] - a[1]);
  }, [items]);

  const visible = useMemo(() => {
    if (!items) return [];
    let list = items;
    if (filterType !== "all") {
      list = list.filter((r) => (r.vehicle_type || "Car") === filterType);
    }
    const sorted = [...list];
    if (sortBy === "newest") sorted.sort((a, b) => b.created_at.localeCompare(a.created_at));
    else if (sortBy === "oldest") sorted.sort((a, b) => a.created_at.localeCompare(b.created_at));
    else if (sortBy === "make") sorted.sort((a, b) => (a.make || "").localeCompare(b.make || ""));
    else if (sortBy === "type")
      sorted.sort((a, b) => (a.vehicle_type || "").localeCompare(b.vehicle_type || ""));
    return sorted;
  }, [items, filterType, sortBy]);

  const chip = (active) =>
    `flex items-center gap-1.5 rounded-full border-2 px-3 py-1.5 font-fredoka text-sm font-medium transition-colors duration-150 ${
      active
        ? "border-primary bg-primary text-primary-foreground"
        : "border-border bg-card text-muted-foreground hover:bg-muted hover:text-foreground"
    }`;

  return (
    <div data-testid="garage-page">
      <div className="mb-6 flex items-center gap-3">
        <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary/15 text-primary">
          <Warehouse className="h-5 w-5" />
        </span>
        <h1 className="font-fredoka text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
          My Garage
        </h1>
        {Array.isArray(items) && <span className="chip">{items.length}</span>}
      </div>

      {items === null ? (
        <div className="flex justify-center py-20">
          <Loader2 className="h-8 w-8 animate-spin text-primary" />
        </div>
      ) : items.length === 0 ? (
        <div
          data-testid="garage-empty"
          className="card-cozy flex flex-col items-center gap-4 p-16 text-center"
        >
          <span className="flex h-16 w-16 items-center justify-center rounded-2xl bg-primary/15 text-primary">
            <ScanLine className="h-8 w-8" />
          </span>
          <p className="font-fredoka text-xl font-semibold text-foreground">
            Your garage is empty
          </p>
          <p className="font-nunito text-sm text-muted-foreground">
            Scan your first vehicle to start collecting
          </p>
          <Link to="/scan" data-testid="garage-scan-cta" className="btn-primary-cozy mt-2 px-6 py-3">
            Start Scanning
          </Link>
        </div>
      ) : (
        <>
          {/* Filter + sort controls */}
          <div className="mb-6 flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
            <div data-testid="type-filters" className="flex flex-wrap gap-2">
              <button
                data-testid="filter-all"
                onClick={() => setFilterType("all")}
                className={chip(filterType === "all")}
              >
                All <span className="opacity-70">{items.length}</span>
              </button>
              {types.map(([t, count]) => {
                const Icon = TYPE_ICONS[t] || Car;
                return (
                  <button
                    key={t}
                    data-testid={`filter-${t}`}
                    onClick={() => setFilterType(t)}
                    className={chip(filterType === t)}
                  >
                    <Icon className="h-3.5 w-3.5" /> {t} <span className="opacity-70">{count}</span>
                  </button>
                );
              })}
            </div>

            <div className="flex items-center gap-2">
              <ArrowUpDown className="h-4 w-4 text-muted-foreground" />
              <select
                data-testid="sort-select"
                value={sortBy}
                onChange={(e) => setSortBy(e.target.value)}
                className="rounded-xl border-2 border-border bg-card px-3 py-2 font-fredoka text-sm font-medium text-foreground outline-none focus:border-primary"
              >
                {SORTS.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.label}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {visible.length === 0 ? (
            <div className="card-cozy p-12 text-center font-nunito text-sm text-muted-foreground">
              No {filterType} vehicles yet.
            </div>
          ) : (
            <Gallery items={visible} onDelete={handleDelete} onOpen={(item) => setOpenId(item.id)} />
          )}
        </>
      )}

      {openId && (
        <VehicleInfoOverlay
          records={visible}
          startId={openId}
          onClose={() => setOpenId(null)}
        />
      )}
    </div>
  );
}
