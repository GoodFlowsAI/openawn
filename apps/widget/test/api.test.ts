import { afterEach, describe, expect, it, vi } from "vitest";
import { ask, ERRORS } from "../src/api";
import { ANSWER, streamed } from "./helpers";

const QUESTION = { question: "Hours?", visitorId: "visitor-123", conversationId: null };

async function collect(fetchResult: Response | Error) {
  vi.stubGlobal("fetch", vi.fn(async () => {
    if (fetchResult instanceof Error) throw fetchResult;
    return fetchResult;
  }));
  const events = [];
  for await (const event of ask("http://api", "agent-1", QUESTION)) events.push(event);
  return events;
}

afterEach(() => vi.unstubAllGlobals());

describe("ask", () => {
  it("turns the stream into chat events", async () => {
    expect(await collect(streamed(ANSWER))).toEqual([
      { type: "start", conversationId: "conv-1" },
      { type: "token", text: "We're open Monday to Friday, " },
      { type: "token", text: "8 am to 5 pm [1]." },
      { type: "sources", sources: [{ url: "https://www.riyada-x.ae/contact/", title: "Contact Us" }] },
    ]);
  });

  it("posts the question, the visitor and the conversation", async () => {
    const fetchMock = vi.fn(async () => streamed(ANSWER));
    vi.stubGlobal("fetch", fetchMock);
    for await (const _ of ask("http://api", "agent-1", { ...QUESTION, conversationId: "conv-1" })) void _;

    const [url, init] = fetchMock.mock.calls[0] as unknown as [string, RequestInit];
    expect(url).toBe("http://api/agents/agent-1/chat");
    expect(JSON.parse(init.body as string)).toEqual({
      question: "Hours?",
      visitor_id: "visitor-123",
      conversation_id: "conv-1",
    });
  });

  it.each([
    [429, ERRORS.busy],
    [503, ERRORS.notSetUp],
    [500, ERRORS.failed],
  ])("HTTP %i becomes a friendly error", async (status, message) => {
    expect(await collect(new Response("{}", { status }))).toEqual([{ type: "error", message }]);
  });

  it("a network failure becomes a friendly error", async () => {
    expect(await collect(new TypeError("Failed to fetch"))).toEqual([{ type: "error", message: ERRORS.failed }]);
  });
});
