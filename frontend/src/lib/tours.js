export const REPLAY_TOUR_EVENT = "pg:replay-tour";

// Re-opens the welcome tour (members) or demo tour (guests) without changing onboarding state.
export function replayTour() {
  window.dispatchEvent(new Event(REPLAY_TOUR_EVENT));
}
