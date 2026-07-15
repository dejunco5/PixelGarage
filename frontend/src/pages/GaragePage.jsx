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
      toast.success("RECORD PURGED");
    } catch {
      toast.error("Delete failed");
    }
  };

  return (
    <div data-testid="garage-page">
      <div className="mb-8 flex items-center gap-3">
        <Warehouse className="h-6 w-6 text-cyan-400" />
        <h1 className="font-display text-3xl font-black tracking-tighter sm:text-4xl">
          MY GARAGE
        </h1>
        {Array.isArray(items) && (
          <span className="font-mono text-sm text-[#4A5568]">[{items.length}]</span>
        )}
      </div>

      {items === null ? (
        <div className="flex justify-center py-20">
          <Loader2 className="h-8 w-8 animate-spin text-cyan-400" />
        </div>
      ) : items.length === 0 ? (
        <div
          data-testid="garage-empty"
          className="flex flex-col items-center gap-4 border border-cyan-400/20 bg-[#0b0c10] p-16 text-center"
        >
          <ScanLine className="h-12 w-12 text-cyan-400/60" />
          <p className="font-display text-xl font-bold tracking-tight">
            YOUR GARAGE IS EMPTY
          </p>
          <p className="font-mono text-xs uppercase tracking-[0.2em] text-[#4A5568]">
            Scan your first vehicle to start collecting
          </p>
          <Link
            to="/scan"
            data-testid="garage-scan-cta"
            className="mt-2 border border-cyan-400 px-6 py-3 font-mono text-xs font-bold uppercase tracking-[0.15em] text-cyan-400 transition-colors duration-150 hover:bg-cyan-400 hover:text-black"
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
