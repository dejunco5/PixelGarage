"""Phase 17 colour-role codemod (one-off): palette classes -> theme tokens, secondary re-roled per file."""
import re, glob
SRC = "/app/frontend/src/"
FAM = {"amber": "warning", "yellow": "warning", "orange": "warning", "emerald": "success", "green": "success",
       "lime": "success", "teal": "success", "red": "destructive", "rose": "destructive"}
BG = {"50": "/10", "100": "/15", "200": "/25", "300": "/40", "400": "/70"}
BD = {"50": "/20", "100": "/30", "200": "/30", "300": "/50", "400": "/70"}
pal = re.compile(r"(?<![\w-])((?:[a-z0-9-]+:)*)(text|bg|border|ring|from|to|via|fill|stroke|shadow|outline|decoration)-(amber|yellow|orange|emerald|green|lime|teal|red|rose)-([0-9]+)(/[0-9]+)?(?![\w-])")


def palette(s):
    def rep(m):
        pre, util, fam, shade, op = m.groups()
        if "dark:" in pre:
            return "\x00"  # the theme token already adapts to dark themes
        tok = FAM[fam]
        if op:
            o = op
        elif util == "bg" or util in ("from", "to", "via"):
            o = BG.get(shade, "")
        elif util in ("border", "ring", "outline"):
            o = BD.get(shade, "")
        else:
            o = ""
        return f"{pre}{util}-{tok}{o}"
    s = pal.sub(rep, s)
    return re.sub(r" ?\x00", "", s)


ACCENT = {"components/DailyQuests.jsx", "components/DiscoverBlocks.jsx", "components/HomeBanner.jsx", "components/ProfileStandings.jsx",
          "components/SpotlightCard.jsx", "components/TierPills.jsx", "pages/WhatsNewPage.jsx", "components/HolidayHunt.jsx"}
SUCCESS = {"components/ProcessingOverlay.jsx", "components/RenderProgressOverlay.jsx", "pages/admin/shared.jsx", "pages/admin/HolidaysTab.jsx"}


def secondary(path, s):
    lines = s.split("\n")
    for i, ln in enumerate(lines):
        if "secondary" not in ln or "btn-secondary-cozy" in ln and ln.count("secondary") == 1:
            continue
        if re.search(r"RelativeDate|SpotDateTime|INFO_DATE|-date|place", ln):
            ln = ln.replace("font-data text-detail text-secondary", "font-nunito text-detail text-secondary").replace("font-data text-body text-secondary\" />", "font-nunito text-body text-secondary\" />")
            lines[i] = ln
            continue
        role = "accent" if path in ACCENT else "success" if path in SUCCESS else None
        if role:
            ln = re.sub(r"(?<![\w-])((?:[a-z0-9-]+:)*)(text|bg|border|ring)-secondary(?![\w-])", rf"\1\2-{role}", ln)
        else:  # neutral: kickers, labels, decorative tints
            ln = re.sub(r"(?<![\w-])((?:[a-z0-9-]+:)*)text-secondary(?![\w-])", r"\1text-muted-foreground", ln)
            ln = re.sub(r"(?<![\w-])((?:[a-z0-9-]+:)*)bg-secondary(/[0-9]+)?(?![\w-])", r"\1bg-muted", ln)
            ln = re.sub(r"(?<![\w-])((?:[a-z0-9-]+:)*)border-secondary(/[0-9]+)?(?![\w-])", r"\1border-border", ln)
        lines[i] = ln
    return "\n".join(lines)


for f in glob.glob(SRC + "**/*.js*", recursive=True):
    if "/components/ui/" in f:
        continue
    rel = f[len(SRC):]
    s = open(f).read(); o = s
    s = palette(s)
    if rel not in ("components/InfoBlocks.jsx", "components/RelativeDate.jsx", "components/SpotDateTime.jsx", "components/EventCard.jsx",
                   "components/TopEventsRow.jsx", "components/MapPopups.jsx"):
        s = secondary(rel, s)
    s = s.replace("btn-secondary-cozy", "btn-ghost-cozy")
    if s != o:
        open(f, "w").write(s)
        print(rel)
