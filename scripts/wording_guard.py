"""Phase 20 wording guard (REQ-234/235): banned visible terms + heading/button casing, over scripts/p20/strings.py's
inventory and the JSX headings/buttons. Allow-list: scripts/wording_guard_allow.txt ("path | term | reason").
  python3 scripts/wording_guard.py [-v]"""
import pathlib, re, sys

sys.path.insert(0, "/app/scripts/p20")
from strings import collect  # noqa: E402

ADMIN = ("pages/Admin", "pages/admin/", "components/admin", "backend/routes/admin", "backend/services/dependency_report",
         "backend/services/integrations_health", "backend/services/usage_limits", "backend/core/backup", "backend/services/admin")
BANNED = [  # (term, regex, member-facing only?)
    ("car", r"\bcars?\b", False), ("Log a route", r"\blog a route\b", False), ("Dailies", r"\bdailies\b", False),
    ("sprite", r"\bsprites?\b", True), ("render", r"\brender(s|ed|ing)?\b", True), ("facet", r"\bfacets?\b", True),
    ("moderation", r"\bmoderation\b", True), ("rate limit", r"\brate[- ]limit", True), ("quota", r"\bquotas?\b", True),
    ("token", r"\btokens?\b", True), ("429", r"\b429\b", True), ("BYOK", r"\bBYOK\b", True), ("user", r"\busers?\b", True),
    ("art (say artwork)", r"(?<!\w)art\b(?! garage)", False), ("meet (say event)", r"\bmeet(s|up|ups)?\b", False),
    ("a Art Garage", r"\ba art garage\b", False), ("Share garage", r"\bshare garage\b", False),
    ("Unlisted", r"\bunlisted\b", False), ("Hidden (say Link only)", r"^hidden$", False), ("Obscured", r"\bobscured\b", False),
    ("points (say XP)", r"\b\d*\s*points\b", False), ("favourite/like", r"\bfavou?rites?\b|\blikes?\b(?= (it|this)|$)", False),
    ("New heart!", r"^new heart!?$", False), ("spotter/collector", r"\b(spotter|collector)s?\b", False),
    ("US spelling", r"\b(customiz\w*|center(ed|s)?|gray|organiz\w*|colors?|colored|favorite\w*|licenses?)\b", False),
    ("Alerts (admin only)", r"\balerts?\b", True), ("Scan (say Capture)", r"\bscan(s|ned)?\b(?! (step|a |the |again|this|it\b))", False),
]
SMALL = {"a", "an", "the", "and", "or", "but", "for", "nor", "on", "at", "to", "by", "of", "in", "up", "as", "vs", "via", "per", "with", "from", "into", "&"}
PROPER = {"Art", "Garage", "Gemini", "Google", "XP", "What's", "New", "Discover", "Feed", "Routes", "Events", "Encyclopedia", "Map",
          "Daily", "Quests", "Hall", "Fame", "OpenAI", "Apple", "Stripe", "AI", "GPS", "GPX", "ICS", "PDF", "CSV", "Community", "Settings",
          "Profile", "Garage's", "OK", "I", "Sunday", "Monday", "UK", "US", "Pro", "Plus", "Free", "Most", "Loved", "Leaderboards", "Standings"}
HEADING = re.compile(r"<(SectionHeading|DialogTitle|AlertDialogTitle|SheetTitle|TabsTrigger|h1|h2)\b[^>]*>\s*([A-Z][^<{}]*?)\s*<", re.S)
HEADING_PROP = re.compile(r'<(PageHeader|InfoSection|DiscoverSection)\b[^>]*?\btitle="([^"]+)"|<(StatBox|StatCard)\b[^>]*?\blabel="([^"]+)"', re.S)
BUTTON = re.compile(r"<(button|Button|Link)\b(?:[^>]|=>)*?className=\"[^\"]*\b(btn-[a-z]+-cozy|pill-cozy)[^\"]*\"(?:[^>]|=>)*?>\s*(?:<[A-Z]\w*[^>]*/>\s*)?([A-Z][^<{}]*?)\s*<", re.S)


def title_ok(t):
    words = re.findall(r"[A-Za-z][\w'’-]*", t)
    return all(w[0].isupper() or (i and w.lower() in SMALL) for i, w in enumerate(words))


def sentence_ok(t):
    words = re.findall(r"[A-Za-z][\w'’-]*", t)
    return all(not w[0].isupper() or w in PROPER or w.isupper() for w in words[1:])


def main():
    allow = [tuple(x.strip() for x in l.split("|")[:2]) for l in pathlib.Path("/app/scripts/wording_guard_allow.txt").read_text().splitlines()
             if l.strip() and not l.startswith("#")] if pathlib.Path("/app/scripts/wording_guard_allow.txt").exists() else []
    allowed = lambda rel, term: any((a == rel or (a.endswith("*") and rel.startswith(a[:-1]))) and t == term for a, t in allow)  # noqa: E731
    found = []
    for rel, n, kind, text in collect():
        admin = rel.startswith(ADMIN)
        for term, rx, member_only in BANNED:
            if member_only and admin:
                continue
            if re.search(rx, text, re.I) and not allowed(rel, term):
                found.append((rel, n, term, text))
    fe = pathlib.Path("/app/frontend/src")
    for f in sorted(fe.rglob("*.jsx")):
        rel = str(f.relative_to(fe))
        if rel.startswith("components/ui/"):
            continue
        s = f.read_text()
        for m in list(HEADING.finditer(s)) + list(HEADING_PROP.finditer(s)):
            t = (m.group(2) or m.group(4) or "").strip()
            if len(t.split()) > 1 and not title_ok(t) and not allowed(rel, "Title Case"):
                found.append((rel, s.count("\n", 0, m.start()) + 1, "Title Case", t))
        for m in BUTTON.finditer(s):
            t = m.group(3).strip()
            if len(t.split()) > 1 and not sentence_ok(t) and not allowed(rel, "sentence case"):
                found.append((rel, s.count("\n", 0, m.start()) + 1, "sentence case", t))
    kk = pathlib.Path("/app/frontend/src/lib/kickers.js").read_text()
    for m in re.finditer(r':\s*"([^"]+)",', kk):
        if len(m.group(1).split()) > 1 and not title_ok(m.group(1)):
            found.append(("lib/kickers.js", kk.count("\n", 0, m.start()) + 1, "Title Case", m.group(1)))
    for r in found:
        print(f"{r[0]}:{r[1]} [{r[2]}] {r[3][:90]}")
    terms = {}
    for r in found:
        terms[r[2]] = terms.get(r[2], 0) + 1
    print("by term:", dict(sorted(terms.items(), key=lambda x: -x[1])))
    print(f"wording_guard: {len(found)} violation(s), {len(allow)} allow-list entries")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
