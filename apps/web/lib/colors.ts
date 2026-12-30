// Readable text on the agent's colour: ink or white, whichever contrasts more.

export const DEFAULT_COLOR = "#C8F051";
export const SWATCHES = ["#C8F051", "#1A3D7C", "#0F766E", "#B45309", "#BE123C", "#6D28D9", "#0E1411"];

export function textOn(color: string): string {
  const hex = /^#[0-9a-f]{6}$/i.test(color) ? color : DEFAULT_COLOR;
  const [r, g, b] = [1, 3, 5].map((i) => {
    const c = parseInt(hex.slice(i, i + 2), 16) / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  const l = 0.2126 * r + 0.7152 * g + 0.0722 * b;
  const ink = 0.0080; // #0E1411
  return (l + 0.05) / (ink + 0.05) >= 1.05 / (l + 0.05) ? "#0E1411" : "#FFFFFF";
}
