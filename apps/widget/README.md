# OpenAwn chat widget

Plain TypeScript in a Shadow DOM, loaded by one script tag. About 5 KB gzipped (the limit is 30 KB; CI fails above it). Licence: MIT (see `LICENSE` in this folder), so customers can embed it on any site.

```html
<script src="https://YOUR_OPENAWN_HOST/widget.js" data-agent="AGENT_ID" defer></script>
```

| Attribute | Meaning |
| --- | --- |
| `data-agent` | The agent's id (required) |
| `data-api` | The OpenAwn API; by default, the address `widget.js` came from |
| `data-position` | `right` or `left`; by default, the side the owner picked on Customize |

It follows "The chat widget" in `docs/design.md`: always light, the agent's colour, the answer streamed in, a source chip under every answer, and an honest "not sure" instead of a guess. When it isn't sure, it asks for the visitor's name and phone (`POST /agents/{id}/leads`), and the owner gets an email.

## How it talks to the API

1. `GET /agents/{id}/widget`: name, site, greeting, colour.
2. `POST /agents/{id}/chat` with `{question, visitor_id, conversation_id}`: the answer streams back as server-sent events (`start`, `token`, `sources` or `not_sure`, `error`, `done`).

The visitor id is random and kept in `localStorage`; no cookies. Every answer is shown as text (`textContent`), never as HTML.

## Work on it

```bash
pnpm install
pnpm test          # vitest, with a fake API
pnpm typecheck
pnpm build         # dist/widget.js
pnpm size          # fails above 30 KB gzipped
```

Try it in a browser against a local API (`docker compose up` in the repository root):

```bash
pnpm build && python3 -m http.server 8080
```

Then open `http://localhost:8080/demo/?agent=AGENT_ID&api=http://localhost:8000`.

## Files

| File | What it does |
| --- | --- |
| `src/main.ts` | Reads the script tag, loads the settings, mounts the widget |
| `src/config.ts` | The script tag's attributes |
| `src/api.ts` | Settings and the streamed answer |
| `src/sse.ts` | Server-sent events parser |
| `src/view.ts` | The widget's DOM, inside a Shadow DOM |
| `src/chat.ts` | One conversation: question in, answer streamed out |
| `src/styles.ts`, `src/icons.ts`, `src/colors.ts` | Look, icons, readable text on the agent's colour |
| `src/text.ts`, `src/visitor.ts` | Citation markers, the visitor's random id |
