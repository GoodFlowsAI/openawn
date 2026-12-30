// Small text helpers for answers.

// The answer cites its sources as [1] or [2][3]; the widget shows them as chips
// under the answer instead, so the markers are taken out of the text.
export function withoutMarkers(text: string): string {
  return text.replace(/\s*\[\d+(?:\s*,\s*\d+)*\]/g, "").replace(/\s*\[\d*$/, "");
}
