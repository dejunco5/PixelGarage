// Shared helpers for rendering membership-tier flair (rings + pills).
// Priority: Admin (teal) > Supporter (gold). Pro has no special ring.

export function ringClass(user) {
  if (!user) return "";
  if (user.is_founder) return "avatar-ring-founder";
  if (user.is_admin) return "avatar-ring-admin";
  if (user.is_supporter) return "avatar-ring-supporter";
  return "";
}
