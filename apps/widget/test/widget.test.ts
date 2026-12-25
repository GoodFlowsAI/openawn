import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { notSureText } from "../src/chat";
import { mount } from "../src/main";
import { ANSWER, SETTINGS, sse, streamed } from "./helpers";

const CONFIG = { agentId: "agent-1", apiUrl: "http://api", position: "right" as "right" | "left" | null };

function fakeApi(answer: string) {
  vi.stubGlobal("fetch", vi.fn(async (url: string) =>
    url.endsWith("/widget") ? new Response(JSON.stringify(SETTINGS)) : streamed(answer),
  ));
}

async function askQuestion(root: ShadowRoot, question: string) {
  (root.querySelector(".launcher") as HTMLButtonElement).click();
  (root.querySelector(".ask input") as HTMLInputElement).value = question;
  (root.querySelector(".ask") as HTMLFormElement).dispatchEvent(new Event("submit", { cancelable: true }));
  await vi.waitFor(() => expect((root.querySelector(".send") as HTMLButtonElement).disabled).toBe(false));
}

const texts = (root: ShadowRoot) => [...root.querySelectorAll(".msg")].map((m) => m.textContent);

beforeEach(() => (document.body.innerHTML = ""));
afterEach(() => vi.unstubAllGlobals());

describe("the widget", () => {
  it("shows a launcher with the agent's name and colour, and the greeting", async () => {
    fakeApi(ANSWER);
    const root = (await mount(CONFIG))!;

    expect(root.querySelector(".launcher")!.textContent).toBe("Ask Riyada X");
    expect(root.querySelector(".panel")!.hasAttribute("hidden")).toBe(true);
    expect(root.querySelector(".title small")!.textContent).toBe("Answers from riyada-x.ae");
    expect((root.querySelector(".oa") as HTMLElement).style.getPropertyValue("--color")).toBe("#C8F051");
    expect(texts(root)).toEqual([SETTINGS.greeting]);
  });

  it("answers with the text streamed in and a source chip", async () => {
    fakeApi(ANSWER);
    const root = (await mount(CONFIG))!;

    await askQuestion(root, "When are you open?");

    expect(texts(root).slice(1, 2)).toEqual(["When are you open?"]);
    expect(root.querySelector(".msg.bot:last-of-type > span")!.textContent).toBe(
      "We're open Monday to Friday, 8 am to 5 pm.",
    );
    const chip = root.querySelector(".chip") as HTMLAnchorElement;
    expect(chip.href).toBe("https://www.riyada-x.ae/contact/");
    expect(chip.textContent).toBe("Source: Contact Us");
    expect(chip.target).toBe("_blank");
  });

  it("says it isn't sure instead of guessing", async () => {
    fakeApi(sse([["start", { conversation_id: "c" }], ["not_sure", {}], ["done", {}]]));
    const root = (await mount(CONFIG))!;

    await askQuestion(root, "How much is a feasibility study?");

    expect(root.querySelector(".msg.bot:last-of-type > span")!.textContent).toBe(notSureText(SETTINGS));
    expect(root.querySelector(".chip")).toBeNull();

    const form = root.querySelector(".lead") as HTMLFormElement;
    (form.elements.namedItem("name") as HTMLInputElement).value = "Asha";
    (form.elements.namedItem("phone") as HTMLInputElement).value = "+971 56 962 0202";
    form.dispatchEvent(new Event("submit", { cancelable: true }));
    await vi.waitFor(() => expect(root.querySelector(".thanks")).not.toBeNull());

    const calls = (fetch as unknown as { mock: { calls: [string, RequestInit][] } }).mock.calls;
    const [url, init] = calls.at(-1)!;
    expect(url).toBe("http://api/agents/agent-1/leads");
    expect(JSON.parse(init.body as string)).toEqual({
      visitor_id: expect.any(String),
      conversation_id: "c",
      name: "Asha",
      phone: "+971 56 962 0202",
      question: "How much is a feasibility study?",
    });
    expect(root.querySelector(".thanks")!.textContent).toBe(
      "Thanks, Asha! Someone from riyada-x.ae will call you soon.",
    );
  });

  it("uses the owner's side of the page and starter questions", async () => {
    vi.stubGlobal("fetch", vi.fn(async (url: string) =>
      url.endsWith("/widget")
        ? new Response(JSON.stringify({ ...SETTINGS, position: "left", starter_questions: ["Opening hours?"] }))
        : streamed(ANSWER),
    ));
    const root = (await mount({ ...CONFIG, position: null }))!;
    expect((root.querySelector(".oa") as HTMLElement).dataset.position).toBe("left");

    (root.querySelector(".starter") as HTMLButtonElement).click();
    await vi.waitFor(() => expect(root.querySelector(".chip")).not.toBeNull());
    expect(texts(root)).toContain("Opening hours?");
    expect(root.querySelector(".starter")).toBeNull();
  });

  it("never renders markup from an answer", async () => {
    fakeApi(sse([["token", { text: '<img src=x onerror="alert(1)">' }], ["sources", { sources: [] }]]));
    const root = (await mount(CONFIG))!;

    await askQuestion(root, "Hi");

    expect(root.querySelector("img")).toBeNull();
    expect(texts(root).at(-1)).toBe('<img src=x onerror="alert(1)">');
  });

  it("does not appear when the agent doesn't exist", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => new Response("{}", { status: 404 })));
    vi.spyOn(console, "warn").mockImplementation(() => {});

    expect(await mount(CONFIG)).toBeNull();
    expect(document.getElementById("openawn-widget")).toBeNull();
  });
});
