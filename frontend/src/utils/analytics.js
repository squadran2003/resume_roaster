// Thin wrapper over self-hosted Umami. No-op when Umami isn't configured or is
// blocked, so callers never need to guard.
export function track(event, data) {
  try {
    if (typeof window !== 'undefined' && window.umami) window.umami.track(event, data)
  } catch {
    // analytics must never break the app
  }
}
