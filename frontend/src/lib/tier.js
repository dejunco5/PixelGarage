// Shared helpers for rendering membership-tier flair (rings + pills).
// Priority: Owner > Admin (teal) > Supporter (gold).

// Podium medal colors (gold / silver / bronze) for leaderboard ranks 0, 1, 2.
// Fixed, semantic "game" colors that stay constant across every theme.
export const RANK_STYLE = {
  0: "bg-yellow-400 text-yellow-950 border-yellow-500",
  1: "bg-slate-300 text-slate-800 border-slate-400",
  2: "bg-amber-600 text-amber-50 border-amber-700",
};

export function ringClass(user) {
  if (!user) return "";
  if (user.is_owner) return "avatar-ring-owner";
  if (user.is_admin) return "avatar-ring-admin";
  if (user.is_supporter) return "avatar-ring-supporter";
  return "";
}
