// The agent's colour fills the launcher, header and the visitor's bubbles. Text on
// it must stay readable whatever colour the owner picks.

const INK = "#0E1411";
const WHITE = "#FFFFFF";
export const FALLBACK = "#C8F051";

export function safeColor(color: string): string {
  return /^#[0-9a-fA-F]{6}$/.test(color) ? color : FALLBACK;
}

// Ink or white, whichever contrasts more with the colour (WCAG contrast ratio).
export function textOn(color: string): string {
  const background = luminance(safeColor(color));
  const withInk = contrast(background, luminance(INK));
  const withWhite = contrast(background, luminance(WHITE));
  return withInk >= withWhite ? INK : WHITE;
}

function luminance(hex: string): number {
  const [r, g, b] = [1, 3, 5].map((i) => {
    const c = parseInt(hex.slice(i, i + 2), 16) / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function contrast(a: number, b: number): number {
  return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
}
