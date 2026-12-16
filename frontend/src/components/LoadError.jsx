import { RefreshCw } from "lucide-react";
import EmptyState from "@/components/EmptyState";

// Shown when a list or page fails to load, so a failure never looks like "nothing here".
export default function LoadError({ onRetry, testid = "load-error", what = "this" }) {
  return (
    <EmptyState
      testid={testid}
      variant="filtered"
      title="Couldn't load right now"
      description={`Something went wrong loading ${what}. Check your connection and try again.`}
    >
      <button type="button" data-testid={`${testid}-retry`} onClick={onRetry} className="btn-primary-cozy btn-md">
        <RefreshCw className="icon-md" /> Try again
      </button>
    </EmptyState>
  );
}
