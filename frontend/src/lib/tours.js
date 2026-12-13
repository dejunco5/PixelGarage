export const REPLAY_TOUR_EVENT = "pg:replay-tour";

// Re-opens the welcome tour (members) or demo tour (guests) without changing onboarding state.
export function replayTour(step = 0) {
  window.dispatchEvent(new CustomEvent(REPLAY_TOUR_EVENT, { detail: { step } }));
}
