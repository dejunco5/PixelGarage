import { useState, useEffect, useRef } from "react";
import { Search, X } from "lucide-react";
import api from "@/lib/api";

export default function SearchBox({
  value,
  onValueChange,
  suggestUrl,
  placeholder = "Search…",
  inputTestid = "search-input",
  clearTestid = "search-clear",
}) {
  const [suggestions, setSuggestions] = useState([]);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);
  const suppress = useRef(false);
  const blurTimer = useRef(null);

  // Avoid a setState after unmount if a blur is pending.
  useEffect(() => () => clearTimeout(blurTimer.current), []);

  // Fetch suggestions (debounced) as the user types.
  useEffect(() => {
    const term = value.trim();
    if (!suggestUrl || suppress.current || term.length < 1) {
      setSuggestions([]);
      return;
    }
    let cancelled = false;
    const t = setTimeout(async () => {
      try {
        const { data } = await api.get(`${suggestUrl}?q=${encodeURIComponent(term)}`);
        if (!cancelled) {
          setSuggestions(Array.isArray(data) ? data : []);
          setActive(-1);
        }
      } catch {
        if (!cancelled) setSuggestions([]);
      }
    }, 200);
    return () => {
      cancelled = true;
      clearTimeout(t);
    };
  }, [value, suggestUrl]);

  const pick = (s) => {
    suppress.current = true;
    onValueChange(s);
    setOpen(false);
    setSuggestions([]);
  };

  const onChange = (e) => {
    suppress.current = false;
    onValueChange(e.target.value);
    setOpen(true);
  };

  const onKeyDown = (e) => {
    if (!open || suggestions.length === 0) return;
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setActive((a) => (a + 1) % suggestions.length);
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setActive((a) => (a <= 0 ? suggestions.length - 1 : a - 1));
    } else if (e.key === "Enter") {
      if (active >= 0) {
        e.preventDefault();
        pick(suggestions[active]);
      } else {
        setOpen(false);
      }
    } else if (e.key === "Escape") {
      setOpen(false);
    }
  };

  const showList = open && suggestions.length > 0;

  return (
    <div className="relative">
      <Search className="pointer-events-none absolute left-3.5 top-1/2 icon-md -translate-y-1/2 text-muted-foreground" />
      <input
        data-testid={inputTestid}
        value={value}
        onChange={onChange}
        onKeyDown={onKeyDown}
        onFocus={() => value.trim() && suggestions.length && setOpen(true)}
        onBlur={() => {
          blurTimer.current = setTimeout(() => setOpen(false), 150);
        }}
        placeholder={placeholder}
        autoComplete="off"
        className="h-10 w-full rounded-xl border-2 border-border bg-card py-0 pl-10 pr-10 font-nunito text-body text-foreground outline-none transition-colors focus:border-primary"
      />
      {value && (
        <button
          data-testid={clearTestid}
          onClick={() => {
            suppress.current = true;
            onValueChange("");
            setOpen(false);
          }}
          className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
          title="Clear search"
        >
          <X className="icon-md" />
        </button>
      )}

      {showList && (
        <ul
          data-testid={`${inputTestid}-suggestions`}
          className="absolute z-30 mt-2 max-h-72 w-full overflow-auto rounded-xl border-2 border-border bg-card py-1 shadow-lg"
        >
          {suggestions.map((s, i) => (
            <li key={s}>
              <button
                data-testid={`${inputTestid}-suggestion-${i}`}
                onMouseDown={(e) => e.preventDefault()}
                onClick={() => pick(s)}
                className={`flex w-full items-center gap-2 px-3.5 py-2 text-left font-nunito text-body transition-colors ${
                  i === active
                    ? "bg-primary text-primary-foreground"
                    : "text-foreground hover:bg-muted"
                }`}
              >
                <Search className="icon-sm opacity-60" />
                {s}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
