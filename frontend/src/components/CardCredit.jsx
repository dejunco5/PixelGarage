import { useNavigate } from "react-router-dom";
import { CardPerson } from "@/components/InfoBlocks";

// Bottom-left member credit on cards (avatar + label + name, opens their profile).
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
      <CardPerson label={label} name={name} picture={picture} frame={frame} linked={Boolean(userId)} />
    </button>
  );
}
