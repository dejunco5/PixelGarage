// Shared helpers for rendering membership-tier flair (rings + pills).
// Priority: Owner > Admin (teal) > Supporter (gold).

export function ringClass(user) {
  if (!user) return "";
  if (user.is_owner) return "avatar-ring-owner";
  if (user.is_admin) return "avatar-ring-admin";
  if (user.is_supporter) return "avatar-ring-supporter";
  return "";
}
