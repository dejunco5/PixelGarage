// Maps a backend notification link (web-style, e.g. "/u/<id>",
// "/garage?focus=<id>", "/routes/<id>", "/events/<id>",
// "/feed?view=discover&focusTile=<id>") to the matching mobile route.
// Shared by the in-app notification list and native push taps so both navigate
// identically. Returns an expo-router href, or null when there's no good match
// (caller just opens the app).

function getParam(queryStr: string, key: string): string | null {
  for (const pair of queryStr.split("&")) {
    if (!pair) continue;
    const idx = pair.indexOf("=");
    const k = idx >= 0 ? pair.slice(0, idx) : pair;
    const v = idx >= 0 ? pair.slice(idx + 1) : "";
    if (decodeURIComponent(k) === key) return decodeURIComponent(v);
  }
  return null;
}

export function routeForLink(link?: string | null): any | null {
  if (!link || typeof link !== "string") return null;
  const [path, queryStr = ""] = link.split("?");

  // Public collector profile — backend emits "/u/<id>".
  const uMatch = path.match(/^\/(?:u|user)\/(.+)$/);
  if (uMatch) return { pathname: "/user/[id]", params: { id: uMatch[1] } };

  // Vehicle detail — direct path, or a garage "focus" query (reactions).
  const vMatch = path.match(/^\/(?:vehicle|garage)\/(.+)$/);
  if (vMatch) return { pathname: "/vehicle/[id]", params: { id: vMatch[1] } };
  if (path === "/garage") {
    const focus = getParam(queryStr, "focus");
    if (focus) return { pathname: "/vehicle/[id]", params: { id: focus } };
    return "/(tabs)/garage";
  }

  // Route detail.
  const rMatch = path.match(/^\/(?:route|routes)\/(.+)$/);
  if (rMatch) return { pathname: "/route/[id]", params: { id: rMatch[1] } };
  if (path === "/routes") return "/routes";

  // Event detail.
  const eMatch = path.match(/^\/(?:event|events)\/(.+)$/);
  if (eMatch) return { pathname: "/event/[id]", params: { id: eMatch[1] } };
  if (path === "/events") return "/events";

  // Discover feed — spotlight tiles focus a vehicle; leaderboard panel.
  if (path === "/feed" || path === "/community") {
    const tile = getParam(queryStr, "focusTile");
    if (tile) return { pathname: "/vehicle/[id]", params: { id: tile } };
    if (getParam(queryStr, "panel") === "leaderboards") return "/leaderboard";
    return "/(tabs)/feed";
  }

  if (path === "/scan") return "/(tabs)/capture";
  if (path === "/profile") return "/profile";
  if (path === "/hunts") return "/hunts";
  if (path === "/discover") return "/discover";
  if (path === "/leaderboard") return "/leaderboard";
  if (path === "/connections") return "/connections";
  return null;
}
