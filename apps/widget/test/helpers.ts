// A fake API for the widget's tests: canned settings and a streamed answer.

export const SETTINGS = {
  name: "Riyada X",
  site_host: "riyada-x.ae",
  greeting: "Hi! Ask me anything about Riyada X.",
  color: "#C8F051",
};

export function sse(events: [string, unknown][]): string {
  return events.map(([name, data]) => `event: ${name}\ndata: ${JSON.stringify(data)}\n\n`).join("");
}

// The body arrives in small pieces, cut anywhere, like a real network.
export function streamed(body: string, pieceSize = 7): Response {
  const bytes = new TextEncoder().encode(body);
  const stream = new ReadableStream<Uint8Array>({
    start(controller) {
      for (let i = 0; i < bytes.length; i += pieceSize) controller.enqueue(bytes.slice(i, i + pieceSize));
      controller.close();
    },
  });
  return new Response(stream, { status: 200, headers: { "content-type": "text/event-stream" } });
}

export const ANSWER = sse([
  ["start", { conversation_id: "conv-1" }],
  ["token", { text: "We're open Monday to Friday, " }],
  ["token", { text: "8 am to 5 pm [1]." }],
  ["sources", { sources: [{ url: "https://www.riyada-x.ae/contact/", title: "Contact Us" }] }],
  ["done", {}],
]);
