import { useNavigate } from "react-router-dom";
import { User } from "lucide-react";
import { mediaUrl } from "@/lib/api";
import { FRAME_CLASS } from "@/lib/frames";

// Bottom-left member credit on cards (avatar + name, opens their profile).
export default function CardCredit({ userId, name, picture, frame, label, testid }) {
  const navigate = useNavigate();
  return (
    <button
      type="button"
      data-testid={testid}
      onClick={(e) => { e.stopPropagation(); if (userId) navigate(`/u/${userId}`); }}
      disabled={!userId}
      title={userId ? "View profile" : undefined}
      className="flex min-w-0 items-center gap-1.5 text-left disabled:cursor-default"
    >
      {picture ? (
        <img src={mediaUrl(picture)} alt="" className={`h-6 w-6 shrink-0 rounded-full object-cover ${FRAME_CLASS[frame] || ""}`} />
      ) : (
        <span className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-primary/15 text-primary ${FRAME_CLASS[frame] || ""}`}>
          <User className="h-3.5 w-3.5" />
        </span>
      )}
      <span className="min-w-0">
        {label && <span className="block font-vt323 text-[10px] uppercase leading-none tracking-widest text-muted-foreground">{label}</span>}
        <span className={`block truncate font-fredoka text-xs font-semibold text-foreground ${userId ? "hover:text-primary" : ""}`}>
          {name || "Anon"}
        </span>
      </span>
    </button>
  );
}
