import { createContext, useCallback, useContext, useState } from "react";
import api from "@/lib/api";
import CommunityVehicleInfo from "@/components/CommunityVehicleInfo";

// openVehicle(id, { own }) opens a vehicle's info on top of whatever is showing (a route's
// "Driven in", the encyclopedia's community list). Own vehicles load the Garage record
// (owner tools), others the community view. Resolves false when it isn't available.
const VehicleDrawerContext = createContext({ openVehicle: async () => false });

export function VehicleDrawerProvider({ children }) {
  const [item, setItem] = useState(null);
  const openVehicle = useCallback(async (id, { own = false } = {}) => {
    try {
      const { data } = await api.get(own ? `/garage/${id}` : `/public/scan/${id}`);
      setItem(data);
      return true;
    } catch {
      return false;
    }
  }, []);
  const close = useCallback(() => setItem(null), []);
  return (
    <VehicleDrawerContext.Provider value={{ openVehicle, item, close }}>{children}</VehicleDrawerContext.Provider>
  );
}

export const useVehicleDrawer = () => useContext(VehicleDrawerContext);

// Rendered inside the route/event drawer providers (the vehicle info can open a route).
export function VehicleDrawerHost() {
  const { item, close } = useContext(VehicleDrawerContext);
  if (!item) return null;
  return <CommunityVehicleInfo key={item.id} item={item} spotlight={{}} stacked onClose={close} onDeleted={close} />;
}
