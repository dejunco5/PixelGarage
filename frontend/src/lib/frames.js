// Earned profile "frames" = coloured avatar glows the user can equip.
// `gate` decides who may equip a frame (mirrors the old special avatars):
//  - "owner" | "admin" | "supporter": by account status
//  - "unlock": earned Easter eggs (ids live in `unlocked_avatars` per account)
export const FRAMES = [
  { id: "owner", label: "Owner", gate: "owner", className: "avatar-ring-owner", hint: "Owner only." },
  { id: "admin", label: "Chrome Warden", gate: "admin", className: "avatar-ring-admin", hint: "Admins only." },
  { id: "supporter", label: "Golden", gate: "supporter", className: "avatar-ring-supporter", hint: "For Art Garage Supporters." },
  { id: "prism", label: "Prism", gate: "unlock", className: "avatar-frame-prism", hint: "Collect one of every vehicle type." },
  { id: "monster", label: "Trailhog", gate: "unlock", className: "avatar-frame-monster", hint: "Log 100 km of routes." },
  { id: "phantom", label: "Night Phantom", gate: "unlock", className: "avatar-frame-phantom", hint: "Collect 25 vehicles." },
  { id: "duck", label: "Lucky", gate: "unlock", className: "avatar-frame-duck", hint: "React to 25 community rides." },
];

export const FRAME_CLASS = Object.fromEntries(FRAMES.map((f) => [f.id, f.className]));

// Frames this account is entitled to equip (admins get them all).
export function earnedFrames(user, unlocked = []) {
  return FRAMES.filter((f) => {
    if (user?.is_admin) return true;
    if (f.gate === "owner") return user?.is_owner;
    if (f.gate === "admin") return user?.is_admin;
    if (f.gate === "supporter") return user?.is_supporter;
    return (unlocked || []).includes(f.id);
  });
}
