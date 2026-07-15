import { useState, useEffect, useCallback } from "react";
import { toast } from "sonner";
import { Warehouse, Loader2, ScanLine } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import api from "@/lib/api";
import Gallery from "@/components/Gallery";
import { useAuth } from "@/context/AuthContext";

export default function GaragePage() {
  const [items, setItems] = useState(null);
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

  return (
    <div data-testid="garage-page">
      <div className="mb-8 flex items-center gap-3">
        <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary/15 text-primary">
          <Warehouse className="h-5 w-5" />
        </span>
        <h1 className="font-fredoka text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
          My Garage
        </h1>
        {Array.isArray(items) && (
          <span className="chip">{items.length}</span>
        )}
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
          <Link
            to="/scan"
            data-testid="garage-scan-cta"
            className="btn-primary-cozy mt-2 px-6 py-3"
          >
            Start Scanning
          </Link>
        </div>
      ) : (
        <Gallery items={items} onDelete={handleDelete} />
      )}
    </div>
  );
}
