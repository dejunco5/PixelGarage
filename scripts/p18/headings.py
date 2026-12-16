"""Phase 18 one-off: turn `<hN className="section-heading ...">` headings into the shared <SectionHeading>."""
import re, glob
SRC = "/app/frontend/src/"
KEYS = [("Build your own garage", "share-cta"), ("Appearance", "appearance"), ("Location", "location"), ("Units", "units"),
        ("Needs attention", "attention"), ("Maintenance", "maintenance"), ("Two-factor", "two-factor"),
        ("Recent operational", "ops-events"), ("Scan usage", "scan-usage"), ("Email queue", "email-queue"),
        ("Recent comments", "recent-comments"), ("How rarity works", "how-rarity"), ("About Art Garage", "about-artworks"),
        ("Bring your own Gemini", "own-key"), ("Report", "report"), ("Save route", "save-route"), ("Happening now", "happening-now"),
        ("Community spotlights", "spotlights"), ("Leaderboard ranks", "ranks"), ("Manage", "manage"), ("Comments", "comments")]
FILEKEY = {"pages/SettingsPage.jsx": "account", "pages/WhatsNewPage.jsx": "whats-new", "pages/SupportPage.jsx": "support",
           "components/legal/PrivacyContent.jsx": "legal", "components/legal/TermsContent.jsx": "legal", "components/EventPhotos.jsx": "photos",
           "components/SceneGallery.jsx": "scenes", "components/DailyQuests.jsx": "dailies", "pages/admin/DependenciesTab.jsx": "maintenance",
           "pages/admin/SystemTab.jsx": "ops-events", "pages/admin/UsersTab.jsx": "attention", "pages/KeyGuidePage.jsx": "own-key",
           "components/CommentsSection.jsx": "comments", "components/InfoBlocks.jsx": "manage"}
pat = re.compile(r'<(h[1-4]|p)(\s[^>]*?)?className=(?:"section-heading([^"]*)"|\{`section-heading([^`]*)`\})([^>]*)>(.*?)</\1>', re.S)
n = 0
for f in glob.glob(SRC + "**/*.jsx", recursive=True):
    rel = f[len(SRC):]
    if rel in ("components/SectionHeading.jsx",) or rel.startswith("components/ui/"):
        continue
    s = open(f).read(); o = s

    def rep(m):
        global n
        tag, pre, extra1, extra2, post, inner = m.groups()
        extra = (extra1 if extra1 is not None else extra2 or "").strip()
        attrs = ((pre or "") + " " + (post or "")).strip()
        tid = re.search(r'data-testid=(\{`[^`]*`\}|"[^"]*"|\{[^}]*\})', attrs)
        im = re.match(r'\s*(?:\{([A-Z]\w*) && )?<([A-Z]\w*)\s+className=(?:"([^"]*)"|\{`([^`]*)`\})\s*/>\}?\s*', inner)
        icon, icls = None, None
        if im:
            icon = im.group(2) if not im.group(1) else im.group(1)
            c = im.group(3) or im.group(4) or ""
            icls = " ".join(x for x in c.split() if x.startswith("text-") and x != "text-section") or None
            inner = inner[im.end():]
        text = re.sub(r"<[^>]+>|\{[^}]*\}", "", inner).strip()
        key = next((k for t, k in KEYS if text.startswith(t)), FILEKEY.get(rel, "section"))
        props = [f'as="{tag if tag != "p" else "h3"}"', f'kicker="{key}"']
        if icon:
            props.append(f"Icon={{{icon}}}")
        if icls:
            props.append(f'iconClass="{icls}"')
        if extra:
            props.append(f'className="{extra}"' if extra1 is not None else f"className={{`{extra}`}}")
        if tid:
            props.append(f"testid={tid.group(1)}")
        n += 1
        return f"<SectionHeading {' '.join(props)}>{inner.strip()}</SectionHeading>"

    s = pat.sub(rep, s)
    if s != o:
        if "import { SectionHeading" not in s and "SectionHeading }" not in s:
            s = re.sub(r'^(import [^\n]+\n)', r'\1import { SectionHeading } from "@/components/SectionHeading";\n', s, count=1)
        open(f, "w").write(s)
        print(rel)
print("converted", n)
