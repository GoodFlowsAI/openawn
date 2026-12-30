import { describe, expect, it } from "vitest";
import { SseParser } from "../src/sse";

describe("SseParser", () => {
  it("reads events cut at any point", () => {
    const body = 'event: token\ndata: {"text":"Hi"}\n\nevent: done\ndata: {}\n\n';
    const parser = new SseParser();
    const events = [...body].flatMap((char) => parser.feed(char));
    expect(events).toEqual([
      { name: "token", data: '{"text":"Hi"}' },
      { name: "done", data: "{}" },
    ]);
  });

  it("accepts \\r\\n line ends and joins data lines", () => {
    expect(new SseParser().feed("event: x\r\ndata: a\r\ndata: b\r\n\r\n")).toEqual([{ name: "x", data: "a\nb" }]);
  });

  it("waits for the end of an event", () => {
    const parser = new SseParser();
    expect(parser.feed("event: token\ndata: {}")).toEqual([]);
    expect(parser.feed("\n\n")).toEqual([{ name: "token", data: "{}" }]);
  });
});
