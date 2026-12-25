import { describe, expect, it } from "vitest";
import { FALLBACK, safeColor, textOn } from "../src/colors";
import { readConfig } from "../src/config";
import { withoutMarkers } from "../src/text";

describe("withoutMarkers", () => {
  it("takes out citation markers", () => {
    expect(withoutMarkers("Open 8 to 5 [1]. Closed Sundays [2][3].")).toBe("Open 8 to 5. Closed Sundays.");
    expect(withoutMarkers("Fees [1, 2].")).toBe("Fees.");
  });

  it("hides a marker that is still arriving", () => {
    expect(withoutMarkers("Open 8 to 5 [")).toBe("Open 8 to 5");
    expect(withoutMarkers("Open 8 to 5 [1")).toBe("Open 8 to 5");
  });
});

describe("colours", () => {
  it("puts dark text on light colours and white on dark ones", () => {
    expect(textOn("#C8F051")).toBe("#0E1411");
    expect(textOn("#FFFFFF")).toBe("#0E1411");
    expect(textOn("#1A3D7C")).toBe("#FFFFFF");
    expect(textOn("#000000")).toBe("#FFFFFF");
  });

  it("refuses anything but a #RRGGBB colour", () => {
    expect(safeColor("red; background: url(x)")).toBe(FALLBACK);
    expect(safeColor("#123abc")).toBe("#123abc");
  });
});

describe("readConfig", () => {
  const script = (attrs: Record<string, string>) => {
    const tag = document.createElement("script");
    tag.src = "https://openawn.example.com/widget.js";
    for (const [key, value] of Object.entries(attrs)) tag.setAttribute(key, value);
    return tag;
  };

  it("needs data-agent", () => {
    expect(readConfig(script({}))).toBeNull();
  });

  it("uses the script's own address for the API unless data-api says otherwise", () => {
    expect(readConfig(script({ "data-agent": "a1" }))).toEqual({
      agentId: "a1",
      apiUrl: "https://openawn.example.com",
      position: "right",
    });
    expect(readConfig(script({ "data-agent": "a1", "data-api": "http://localhost:8000/", "data-position": "left" })))
      .toEqual({ agentId: "a1", apiUrl: "http://localhost:8000", position: "left" });
  });
});
