import { Heart, MapPinCheck, LocateFixed, Clock, History, ArrowDownAZ, Globe } from "lucide-react";
import { LANDMARK_CATEGORIES } from "@/lib/landmarks";

// Sort options shared by the three landmark places (Encyclopedia, Community check-ins, Garage).
export const LANDMARK_SORTS = {
  name: { id: "name", label: "A–Z", Icon: ArrowDownAZ },
  newest: { id: "newest", label: "Newest", Icon: Clock },
  oldest: { id: "oldest", label: "Oldest", Icon: History },
  nearest: { id: "nearest", label: "Nearest me", Icon: LocateFixed },
  loved: { id: "loved", label: "Most loved", Icon: Heart },
  visited: { id: "visited", label: "Most visited", Icon: MapPinCheck },
};

// Filter & Sort sheet sections: category, country and sort (REQ-357). Countries are [{ name, count }].
export function landmarkSections({ prefix, cats, setCats, catCounts = {}, countries, setCountries, countryOptions = [], sort, onSort, sorts, defaultSort }) {
  return [
    {
      key: `${prefix}-cat`, label: "Category", multi: true, value: cats, onChange: setCats, defaultId: "all",
      options: [{ id: "all", label: "All" }, ...LANDMARK_CATEGORIES.map((c) => ({ id: c.id, label: c.label, Icon: c.Icon, count: catCounts[c.id] }))],
    },
    {
      key: `${prefix}-country`, label: "Country", multi: true, value: countries, onChange: setCountries, defaultId: "all",
      options: [{ id: "all", label: "All" }, ...countryOptions.map((c) => ({ id: c.name, label: c.name, Icon: Globe, count: c.count }))],
    },
    { key: `${prefix}-sort`, label: "Sort", value: sort, onChange: onSort, defaultId: defaultSort, options: sorts.map((s) => LANDMARK_SORTS[s]) },
  ];
}

// Query params for the landmark endpoints (country names can hold commas, so they're joined with "|").
export const landmarkParams = ({ q, cats, countries, sort, me }) => ({
  q: q || "", category: cats.join(","), country: countries.join("|"), sort,
  ...(sort === "nearest" && me ? { lat: me.lat, lng: me.lng } : {}),
});
