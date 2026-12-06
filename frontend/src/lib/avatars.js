// Special/unlockable profile avatars. `gate` decides visibility in the picker:
//  - "owner": the Owner account only
//  - "supporter": Supporters (and Admins)
//  - "admin": Admins only
//  - "unlock": earned Easter eggs (ids live in `unlocked_avatars` per account)
export const SPECIAL_AVATARS = [
  { id: "owner", src: "/avatars/av_founder.png", label: "Owner's Roadster", gate: "owner", hint: "Owner only." },
  { id: "supporter", src: "/avatars/av_supporter.png", label: "Golden Cruiser", gate: "supporter", hint: "For PixelGarage Supporters." },
  { id: "admin", src: "/avatars/av_admin.png", label: "Chrome Warden", gate: "admin", hint: "Admins only." },
  { id: "prism", src: "/avatars/av_prism.png", label: "Prism Racer", gate: "unlock", hint: "Collect one of every vehicle type." },
  { id: "monster", src: "/avatars/av_monster.png", label: "Trailhog", gate: "unlock", hint: "Log 100 km of routes." },
  { id: "phantom", src: "/avatars/av_phantom.png", label: "Night Phantom", gate: "unlock", hint: "Collect 25 vehicles." },
  { id: "duck", src: "/avatars/av_duck.png", label: "Lucky Duck", gate: "unlock", hint: "React to 25 community rides." },
];

export const AVATAR_MAP = Object.fromEntries(SPECIAL_AVATARS.map((a) => [a.id, a]));
