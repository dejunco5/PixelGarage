#!/usr/bin/env python3
"""Phase 16 style guard (REQ-195/196, Q-37): keeps frontend/src on the design system.
  python3 scripts/style_guard.py            # exit 1 and list violations if any
Rules
  text-arbitrary  arbitrary text sizes like text-[11px] (use the type-scale tokens)
  text-size       stock Tailwind sizes text-xs … text-9xl (use page/section/sub/title/body/detail/fine)
  font            font-mono / font-vt323 (use font-data)
  icon-concept    a non-dictionary icon for a dictionary concept, or Sparkles outside artwork/AI files
  icon-size       lucide icons sized with h-*/w-*/size= or a custom strokeWidth, or an icon-* class outside the token set
                  (icon-sm / md / lg / xl / art / feature / feature-lg; context rules in CODE_ATLAS)
  button-radius   a <button> with its own rounded-* radius instead of btn-*-cozy / pill-cozy / tap-surface
  button-size     a btn-*-cozy variant without one of btn-sm / btn-md / btn-lg / btn-icon / btn-icon-sm
  color-palette   hard-coded Tailwind palette colours (amber-500, emerald-600 …); use theme tokens
                  (primary / secondary / accent / warning / success / destructive / muted / foreground) or the rarity map.
                  white/black stay allowed: they are reserved for text and scrims over photos and artwork, which must not theme.
  color-hex       hex colours in components (theme definitions, the rarity map, map tiles and canvas art are allow-listed)
  role-secondary  secondary colour outside the time/place surfaces (TIME_PLACE_FILES)
  role-accent     accent colour outside the celebration surfaces (CELEBRATION_FILES)
  role-button     btn-secondary-cozy (retired in Phase 17: actions are primary or ghost)
  heading-shared  a section heading not using the shared <SectionHeading> (raw .section-heading or a hand-rolled
                  Fredoka text-section bold h2/h3)
  stat-shared     a stat box not using the shared <StatBox> (a local Stat*/StatTile/StatCard component, or a
                  big font-data text-page value outside StatBox)
  heading-count   a count typed inside a <SectionHeading> title instead of its `count` prop (shared heading-count gap)
  close-button    a Close button (aria-label/title "Close") that isn't btn-ghost-cozy btn-icon-sm (Phase 18b pairing)
  brand-primary   primary on the brand marks: the vehicle-title model and the wordmark's "Garage". Approved brand
                  exception (owner, Phase 18); allow-listed where those marks are defined.
Allow-list: scripts/style_guard_allow.txt, one `glob | rule | reason` per line (reason required)."""
import fnmatch
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "frontend" / "src"
ALLOW = Path(__file__).with_name("style_guard_allow.txt")

ICON_TOKENS = {"sm", "md", "lg", "xl", "art", "feature", "feature-lg"}

# Icon dictionary (CODE_ATLAS "Design system"): concept -> the one lucide icon.
ICON_DICTIONARY = {
    "share": "Share2", "date": "Calendar", "driven date": "Route", "event": "CalendarDays", "comments": "MessageCircle",
    "filter": "SlidersHorizontal", "back": "ArrowLeft", "close": "X", "admin": "ShieldCheck",
    "heart": "Heart", "place": "MapPin", "map": "Map", "route": "Route", "artwork/AI": "Sparkles",
    "settings": "Settings", "type": "Shapes", "generation": "GitBranch", "trim": "Tag", "traits": "Award",
    "colour": "PaintBucket", "rarity": "Gem", "time": "Clock", "distance": "Ruler", "delete": "Trash2",
    "edit": "Pencil", "add": "Plus", "search": "Search", "info": "Info", "warning": "AlertTriangle",
    "success": "CheckCircle2", "loading": "Loader2", "user": "User", "members": "Users", "follow": "UserPlus",
    "private": "Lock", "public": "Globe", "external link": "ExternalLink", "download": "Download",
    "upload": "Upload", "notifications": "Bell", "email": "Mail", "key": "KeyRound", "badge": "Award",
    "quest": "Target", "streak": "Flame", "owned": "Key", "mark read": "CheckCheck", "leaderboard": "Trophy", "scan": "ScanLine", "camera": "Camera",
    "report": "Flag", "news": "Newspaper", "what's new": "Megaphone", "holiday": "PartyPopper", "theme": "Palette",
    "highlights": "Star", "garage": "Warehouse", "vehicle": "Car", "location accuracy": "Crosshair",
    # Phase 25 landmarks: the concept, check-in, passport, list view and the 11 category icons.
    "landmark": "Landmark", "check-in": "MapPinCheck", "passport": "Stamp", "list view": "List",
    "race tracks": "Gauge", "roads & passes": "Mountain", "car-culture spots": "CarFront", "garages & factories": "Wrench",
    "transport museums": "Building2", "airports": "Plane", "marinas & harbours": "Anchor", "heritage rail": "TrainFront",
    "space centres": "Rocket", "cycling landmarks": "Bike", "off-road parks": "TreePine",
}
# Synonyms that may not be used: each maps to the concept whose icon replaces it.
BANNED_ICONS = {
    "Share": "share", "Forward": "share", "CalendarClock": "event", "CalendarCheck": "event", "CalendarHeart": "event",
    "CalendarPlus": "event", "MessageSquare": "comments", "MessagesSquare": "comments", "MessageCircleHeart": "comments",
    "Filter": "filter", "ListFilter": "filter", "XCircle": "close", "CircleX": "close", "Shield": "admin",
    "Cog": "settings", "MapPinned": "place", "Waypoints": "route", "Wand2": "artwork/AI", "Wand": "artwork/AI",
    "WandSparkles": "artwork/AI", "Pen": "edit", "PenLine": "edit", "Edit": "edit", "Trash": "delete",
    "Loader": "loading", "LoaderCircle": "loading", "BellRing": "notifications", "AlertCircle": "warning",
    "XOctagon": "warning", "Medal": "badge", "Timer": "time", "Rss": "news", "Wand2": "artwork/AI",
}
# Sparkles is the artwork/AI icon only: these are the artwork/AI surfaces allowed to import it.
SPARKLES_FILES = {
    "components/BackgroundPicker.jsx", "components/MakeSpriteButton.jsx", "components/RenderProgressOverlay.jsx",
    "components/ResultView.jsx", "components/SceneGallery.jsx", "components/SpriteControls.jsx",
    "components/VehicleInfoOverlay.jsx", "pages/FeedPage.jsx", "pages/GarageSharePage.jsx", "pages/admin/WhatsNewTab.jsx",
}
PALETTE = "slate|gray|zinc|neutral|stone|red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose"
UTIL = "text|bg|border|ring|from|to|via|fill|stroke|shadow|outline|decoration|divide|caret|placeholder|accent"
# Secondary = time and place only (dates, place names, the details-line date accent).
TIME_PLACE_FILES = {"components/InfoBlocks.jsx", "components/RelativeDate.jsx", "components/SpotDateTime.jsx",
                    "components/EventCard.jsx", "components/TopEventsRow.jsx", "components/MapPopups.jsx",
                    "components/SpottedAt.jsx", "components/LandmarkDetail.jsx"}  # landmark place links (Phase 25/27)
# Accent = celebration only (streaks, XP, level, badges, "new", Hall of fame, quest completion, confetti).
CELEBRATION_FILES = {"components/HeroStreaks.jsx", "components/StreakRiskBanner.jsx", "components/LevelProgress.jsx",
                     "components/BadgeCard.jsx", "components/BadgeVault.jsx", "components/BadgeDetailDialog.jsx",
                     "components/DailyQuests.jsx", "components/WeeklyChallenge.jsx", "components/CommunityPanel.jsx",
                     "components/ProfileStandings.jsx", "components/SpotlightCard.jsx", "components/HomeBanner.jsx",
                     "components/TierPills.jsx", "components/HolidayHunt.jsx", "components/LicenseCard.jsx",
                     "pages/WhatsNewPage.jsx", "components/WhatsNewPopup.jsx",
                     "components/CollectConfirmDialog.jsx", "components/ResultView.jsx", "pages/ProfilePage.jsx",
                     "components/BadgeToast.jsx", "components/LevelUpToast.jsx", "components/RarityLadder.jsx", "components/SceneShowcase.jsx"}
SYSTEM_BUTTON = re.compile(r"(?<![\w-])(btn-(primary|ghost|secondary|danger)-cozy|pill-cozy|tap-surface)(?![\w-])")
RULES = [
    ("text-arbitrary", re.compile(r"(?<![\w-])(?:[a-z0-9]+:)*text-\[(?:[0-9.]|clamp|calc|length:)[^\]]*\]")),
    ("text-size", re.compile(r"(?<![\w\-./])(?:[a-z0-9]+:)*text-(?:xs|sm|base|lg|xl|[2-9]xl)(?![\w-])")),
    ("font", re.compile(r"(?<![\w-])font-(?:mono|vt323)(?![\w-])")),
    ("color-palette", re.compile(rf"(?<![\w-])(?:[a-z0-9-]+:)*(?:{UTIL})-(?:{PALETTE})-[0-9]+(?:/[0-9]+)?(?![\w-])")),
    ("color-hex", re.compile(r"(?<![\w&/-])#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3})(?![\w-])")),
    ("role-button", re.compile(r"(?<![\w-])btn-secondary-cozy(?![\w-])")),
    ("brand-primary", re.compile(r'modelClassName = "text-primary"|<span className="text-primary">Garage</span>')),
]
ROLE_SECONDARY = re.compile(r"(?<![\w-])(?:[a-z0-9-]+:)*(?:text|bg|border|ring|fill|stroke|from|to|via)-secondary(?:/[0-9]+)?(?![\w-])")
ROLE_ACCENT = re.compile(r"(?<![\w-])(?:[a-z0-9-]+:)*(?:text|bg|border|ring|fill|stroke|from|to|via)-accent(?:-foreground)?(?:/[0-9]+)?(?![\w-])")


def load_allow():
    out = []
    for line in ALLOW.read_text().splitlines() if ALLOW.exists() else []:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        parts = [p.strip() for p in line.split("|")]
        if len(parts) != 3 or not parts[2]:
            sys.exit(f"style_guard: allow-list line needs `glob | rule | reason`: {line!r}")
        out.append(parts)
    return out


def lucide_names(text):
    names = {}
    for m in re.finditer(r'import\s*\{([^}]*)\}\s*from\s*"lucide-react"', text, re.S):
        for part in m.group(1).split(","):
            part = part.strip()
            if part:
                orig, _, alias = part.partition(" as ")
                names[(alias or orig).strip()] = orig.strip()
    return names


def scan(path, rel, text):
    found = []
    line_of = lambda i: text.count("\n", 0, i) + 1
    for rule, rx in RULES:
        for m in rx.finditer(text):
            found.append((rule, line_of(m.start()), m.group(0)))
    if rel not in TIME_PLACE_FILES:
        for m in ROLE_SECONDARY.finditer(text):  # a date/place element on the same line is a time/place use
            ln = text[text.rfind("\n", 0, m.start()) + 1:text.find("\n", m.start())]
            if not re.search(r"RelativeDate|SpotDateTime|INFO_DATE|-date\b|place", ln):
                found.append(("role-secondary", line_of(m.start()), m.group(0)))
    if rel not in CELEBRATION_FILES:
        found += [("role-accent", line_of(m.start()), m.group(0)) for m in ROLE_ACCENT.finditer(text)]
    if rel not in ("components/SectionHeading.jsx",) and not rel.endswith(".css"):
        for m in re.finditer(r'className=(?:"|\{`)section-heading(?![\w-])|<h[12]\b[^>]*className="[^"]*font-fredoka[^"]*text-section[^"]*font-bold', text):
            found.append(("heading-shared", line_of(m.start()), m.group(0)[:70]))
    if rel != "components/StatBox.jsx":
        for m in re.finditer(r"function Stat(?:Tile|Card|Box)?\b|font-data text-page\b", text):
            found.append(("stat-shared", line_of(m.start()), m.group(0)))
    for m in ([] if rel.endswith(".css") else re.finditer(r'(?<![\w-])icon-([a-z][\w-]*)', text)):
        if m.group(1) not in ICON_TOKENS:
            found.append(("icon-size", line_of(m.start()), f"icon-{m.group(1)} is not an icon size token"))
    for m in re.finditer(r"<(?:button|DialogPrimitive\.Close)\b(?:[^>]|=>)*?>(?=\s*<|\s*\{|\s*\w)", text, re.S):
        tag = m.group(0)
        if re.search(r'(aria-label|title)="Close"', tag) and not ("btn-ghost-cozy" in tag and "btn-icon-sm" in tag):
            found.append(("close-button", line_of(m.start()), "Close button must be btn-ghost-cozy btn-icon-sm"))
    for m in re.finditer(r"<SectionHeading\b(?:[^>]|=>)*?>(?:(?!</SectionHeading>).)*?<span className=\"font-(?:data|nunito)[^\"]*text-muted-foreground", text, re.S):
        found.append(("heading-count", line_of(m.start()), "use <SectionHeading count={...}>"))
    names = lucide_names(text)
    for local, orig in names.items():
        if orig in BANNED_ICONS:
            found.append(("icon-concept", 1, f"{orig} (use {ICON_DICTIONARY[BANNED_ICONS[orig]]} for {BANNED_ICONS[orig]})"))
        if orig == "Sparkles" and rel not in SPARKLES_FILES:
            found.append(("icon-concept", 1, "Sparkles outside an artwork/AI surface"))
    for m in re.finditer(r"<([A-Z][\w.]*)\b([^<>]*?)/>", text, re.S):
        tag, attrs = m.group(1), m.group(2)
        if tag in names or tag == "Icon" or tag.endswith("Icon"):
            cls = re.search(r'className=(\{`[^`]*`\}|"[^"]*"|\{[^{}]*\})', attrs)
            if (cls and re.search(r"(?<![\w:-])[hw]-[0-9]", cls.group(1))) or re.search(r"\b(size|strokeWidth)=", attrs):
                found.append(("icon-size", line_of(m.start()), f"<{tag} {attrs.strip()[:70]}>"))
    for m in re.finditer(r'className=(\{`[^`]*`\}|"[^"]*")', text):
        v = len(re.findall(r"(?<![\w-])btn-(?:primary|ghost|secondary|danger)-cozy(?![\w-])", m.group(1)))
        z = len(re.findall(r"(?<![\w-])btn-(?:sm|md|lg|icon|icon-sm)(?![\w-])", m.group(1)))
        if v and not z:
            found.append(("button-size", line_of(m.start()), re.sub(r"\s+", " ", m.group(1))[:90]))
    for m in re.finditer(r'iconClassName\s*=\s*"[^"]*(?<![\w:-])[hw]-[0-9]', text):
        found.append(("icon-size", line_of(m.start()), m.group(0)[:70]))
    for m in re.finditer(r"<button\b", text):
        depth, i = 0, m.end()
        while i < len(text):  # find the end of the opening tag, skipping {...} expressions
            c = text[i]
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
            elif c == ">" and depth == 0:
                break
            i += 1
        tag = text[m.start():i]
        if re.search(r"(?<![\w:-])rounded(?:-(?:none|sm|md|lg|xl|2xl|3xl|full))?(?![\w-])", tag) and not SYSTEM_BUTTON.search(tag):
            found.append(("button-radius", line_of(m.start()), re.sub(r"\s+", " ", tag)[:90]))
    return found


def main():
    allow = load_allow()
    used = set()
    violations = []
    for path in sorted(SRC.rglob("*")):
        if path.suffix not in (".js", ".jsx", ".css", ".ts", ".tsx"):
            continue
        rel = str(path.relative_to(SRC))
        for rule, line, snippet in scan(path, rel, path.read_text()):
            hit = next((i for i, (g, r, _) in enumerate(allow) if fnmatch.fnmatch(rel, g) and r in (rule, "*")), None)
            if hit is None:
                violations.append(f"{rel}:{line}: [{rule}] {snippet}")
            else:
                used.add(hit)
    stale = [allow[i] for i in range(len(allow)) if i not in used]
    for v in violations:
        print(v)
    for g, r, _ in stale:
        print(f"stale allow-list entry (matches nothing): {g} | {r}")
    print(f"style_guard: {len(violations)} violation(s), {len(allow)} allow-list entr{'y' if len(allow) == 1 else 'ies'}")
    sys.exit(1 if violations or stale else 0)


if __name__ == "__main__":
    main()
