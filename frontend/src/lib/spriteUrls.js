// Endpoints for a vehicle's render: the live artwork, or a private draft (garage render screen).
export function spriteUrls(id, { draft = false, regenerate = false } = {}) {
  if (draft) {
    const d = `/garage/${id}/sprite/draft`;
    return { start: d, poll: d, cancel: `${d}/cancel`, save: `${d}/save`, discard: d };
  }
  return {
    start: `/garage/${id}/sprite${regenerate ? "?regenerate=true" : ""}`,
    poll: `/garage/${id}`,
    cancel: `/garage/${id}/sprite/cancel`,
  };
}
