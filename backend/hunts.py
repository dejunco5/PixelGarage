"""Holiday Hunts: themed multi-step scan challenges active only during a
holiday window. Steps track progress toward a target count; completing every
step finishes the hunt (once per year), which grants the reusable
"Holiday Hunter" badge + bonus XP via the normal badge/XP recompute."""

# Each hunt is keyed by holiday id. A step matches a collected record via `kind`:
#   color  -> any of `params` is a substring of the record color
#   type   -> record vehicle_type is one of `params`
#   marque -> record make is in one of the marque sets named in `params`
#   any    -> any recognized vehicle
HUNT_DEFS = {
    "halloween": {
        "title": "Halloween Haul",
        "steps": [
            {"id": "spooky", "text": "Collect 3 black or orange vehicles", "kind": "color", "params": ["black", "orange"], "target": 3},
            {"id": "beast", "text": "Collect a truck, van, or bus", "kind": "type", "params": ["truck", "van", "bus"], "target": 1},
        ],
    },
    "christmas": {
        "title": "Christmas Convoy",
        "steps": [
            {"id": "festive", "text": "Collect a red vehicle", "kind": "color", "params": ["red"], "target": 1},
            {"id": "pine", "text": "Collect a green vehicle", "kind": "color", "params": ["green"], "target": 1},
            {"id": "gifts", "text": "Collect any 2 vehicles", "kind": "any", "params": [], "target": 2},
        ],
    },
    "stpatricks": {
        "title": "Lucky Run",
        "steps": [
            {"id": "green", "text": "Collect a green vehicle", "kind": "color", "params": ["green"], "target": 1},
            {"id": "charm", "text": "Collect any 3 vehicles", "kind": "any", "params": [], "target": 3},
        ],
    },
    "holi": {
        "title": "Colour Splash",
        "steps": [
            {"id": "vivid", "text": "Collect 3 red, blue, or green vehicles", "kind": "color", "params": ["red", "blue", "green"], "target": 3},
        ],
    },
    "diwali": {
        "title": "Festival of Lights",
        "steps": [
            {"id": "bright", "text": "Collect 2 white or silver vehicles", "kind": "color", "params": ["white", "silver"], "target": 2},
            {"id": "glow", "text": "Collect a yellow or orange vehicle", "kind": "color", "params": ["yellow", "orange"], "target": 1},
        ],
    },
    "lunar": {
        "title": "Lunar Parade",
        "steps": [
            {"id": "fortune", "text": "Collect 2 red vehicles", "kind": "color", "params": ["red"], "target": 2},
            {"id": "reunion", "text": "Collect any 3 vehicles", "kind": "any", "params": [], "target": 3},
        ],
    },
    "oktoberfest": {
        "title": "Autobahn Fest",
        "steps": [
            {"id": "prost", "text": "Collect 2 German marques", "kind": "marque", "params": ["german"], "target": 2},
            {"id": "convoy", "text": "Collect any 3 vehicles", "kind": "any", "params": [], "target": 3},
        ],
    },
    "nye": {
        "title": "Countdown Cruise",
        "steps": [
            {"id": "sparkle", "text": "Collect 2 white or silver vehicles", "kind": "color", "params": ["white", "silver"], "target": 2},
            {"id": "midnight", "text": "Collect any 3 vehicles", "kind": "any", "params": [], "target": 3},
        ],
    },
}

HUNT_HOLIDAY_IDS = set(HUNT_DEFS.keys())
