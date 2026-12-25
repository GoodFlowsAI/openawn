// Builds the widget inside a Shadow DOM and updates it. All text from the API is
// set with textContent, never innerHTML: an answer can't inject markup.

import type { Settings, Source } from "./api";
import { safeColor, textOn } from "./colors";
import { chatIcon, closeIcon, linkIcon, sendIcon } from "./icons";
import { styles } from "./styles";

export interface BotBubble {
  setText(text: string): void;
  addSources(sources: Source[]): void;
  setNotice(text: string, isError?: boolean): void;
  // The not-sure form. send() returns true when the details were saved.
  askForContact(send: (name: string, phone: string) => Promise<boolean>): void;
}

export interface View {
  onAsk(handler: (question: string) => void): void;
  addUser(text: string): void;
  addBot(): BotBubble;
  setBusy(busy: boolean): void;
  showStarters(questions: string[], pick: (question: string) => void): void;
}

export function createView(root: ShadowRoot, settings: Settings, position: string): View {
  const color = safeColor(settings.color);
  const style = document.createElement("style");
  style.textContent = styles;
  const box = el("div", "oa");
  box.dataset.position = position;
  box.style.setProperty("--color", color);
  box.style.setProperty("--on-color", textOn(color));
  box.innerHTML = `
    <button class="launcher" type="button">${chatIcon}<span></span></button>
    <section class="panel" role="dialog" hidden>
      <header class="header">
        <span class="avatar">${chatIcon}</span>
        <div class="title"><strong></strong><small></small></div>
        <button class="close" type="button" aria-label="Close chat">${closeIcon}</button>
      </header>
      <div class="messages" aria-live="polite"></div>
      <form class="ask">
        <input type="text" placeholder="Ask a question…" aria-label="Your question" maxlength="1000" autocomplete="off">
        <button class="send" type="submit" aria-label="Send">${sendIcon}</button>
      </form>
      <div class="footer">Powered by <a href="https://github.com/GoodFlowsAI/openawn" target="_blank" rel="noopener">OpenAwn</a></div>
    </section>`;
  root.append(style, box);

  const q = <T extends Element>(selector: string) => box.querySelector(selector) as T;
  const launcher = q<HTMLButtonElement>(".launcher");
  const panel = q<HTMLElement>(".panel");
  const messages = q<HTMLElement>(".messages");
  const form = q<HTMLFormElement>(".ask");
  const input = q<HTMLInputElement>(".ask input");
  const send = q<HTMLButtonElement>(".send");

  q<HTMLElement>(".launcher span").textContent = `Ask ${settings.name}`;
  launcher.setAttribute("aria-label", `Open chat with ${settings.name}`);
  panel.setAttribute("aria-label", `Chat with ${settings.name}`);
  q<HTMLElement>(".title strong").textContent = settings.name;
  q<HTMLElement>(".title small").textContent = `Answers from ${settings.site_host}`;
  addMessage("bot", settings.greeting);

  const open = (isOpen: boolean) => {
    box.classList.toggle("open", isOpen);
    panel.hidden = !isOpen;
    (isOpen ? input : launcher).focus();
  };
  launcher.addEventListener("click", () => open(true));
  q<HTMLButtonElement>(".close").addEventListener("click", () => open(false));
  panel.addEventListener("keydown", (event) => {
    if (event.key === "Escape") open(false);
  });

  function addMessage(kind: "bot" | "user", text: string): HTMLElement {
    const message = el("div", `msg ${kind}`);
    message.textContent = text;
    messages.append(message);
    messages.scrollTop = messages.scrollHeight;
    return message;
  }

  return {
    onAsk(handler) {
      form.addEventListener("submit", (event) => {
        event.preventDefault();
        const question = input.value.trim();
        if (!question || send.disabled) return;
        input.value = "";
        handler(question);
      });
    },
    addUser(text) {
      addMessage("user", text);
    },
    addBot() {
      const message = addMessage("bot", "");
      message.classList.add("typing");
      const text = el("span", "");
      message.append(text);
      const scroll = () => (messages.scrollTop = messages.scrollHeight);
      return {
        setText(value) {
          message.classList.toggle("typing", !value);
          text.textContent = value;
          scroll();
        },
        addSources(sources) {
          const list = el("div", "sources");
          for (const source of sources) {
            const chip = el("a", "chip") as HTMLAnchorElement;
            chip.href = source.url;
            chip.target = "_blank";
            chip.rel = "noopener";
            chip.innerHTML = linkIcon;
            const label = el("span", "");
            label.textContent = `Source: ${source.title}`;
            chip.append(label);
            list.append(chip);
          }
          message.append(list);
          scroll();
        },
        setNotice(value, isError = false) {
          message.classList.remove("typing");
          message.classList.toggle("error", isError);
          text.textContent = value;
          scroll();
        },
        askForContact(send) {
          const form = el("form", "lead") as HTMLFormElement;
          form.innerHTML = `
            <input name="name" placeholder="Your name" aria-label="Your name" maxlength="100" required autocomplete="name">
            <input name="phone" type="tel" placeholder="Phone number" aria-label="Phone number" maxlength="40" required autocomplete="tel">
            <button type="submit">Request a call</button>
            <small role="status"></small>`;
          const status = form.querySelector("small") as HTMLElement;
          const button = form.querySelector("button") as HTMLButtonElement;
          form.addEventListener("submit", async (event) => {
            event.preventDefault();
            const value = (key: string) => (form.elements.namedItem(key) as HTMLInputElement).value.trim();
            button.disabled = true;
            status.textContent = "";
            if (await send(value("name"), value("phone"))) {
              const thanks = el("p", "thanks");
              thanks.textContent = `Thanks, ${value("name")}! Someone from ${settings.site_host} will call you soon.`;
              form.replaceWith(thanks);
            } else {
              status.textContent = "Please check your name and number, then try again.";
              button.disabled = false;
            }
            scroll();
          });
          message.append(form);
          scroll();
        },
      };
    },
    setBusy(busy) {
      send.disabled = busy;
    },
    showStarters(questions, pick) {
      if (!questions.length) return;
      const list = el("div", "starters");
      for (const question of questions) {
        const chip = el("button", "starter") as HTMLButtonElement;
        chip.type = "button";
        chip.textContent = question;
        chip.addEventListener("click", () => {
          list.remove();
          pick(question);
        });
        list.append(chip);
      }
      messages.append(list);
    },
  };
}

function el(tag: string, className: string): HTMLElement {
  const element = document.createElement(tag);
  if (className) element.className = className;
  return element;
}
