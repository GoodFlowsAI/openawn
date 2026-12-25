# OpenAwn web app

Next.js, React and Tailwind CSS: the landing page, the setup flow and the dashboard, in one app. Licence: AGPL-3.0 (see the root `LICENSE`). Every screen follows `docs/design.md`; the design tokens are in `styles/tokens.css`.

## Run it

The API must be running (`docker compose up` at the repo root, on http://localhost:8000).

```bash
cd apps/widget && pnpm install && pnpm build   # the web app serves the widget at /widget.js
cd ../web && pnpm install && pnpm dev          # http://localhost:3000
```

The browser calls the API through this app's `/api/*` (see `next.config.ts`), so the sign-in cookie is first-party. The chat calls the API directly, like the widget. Set `API_URL` (server side) and `NEXT_PUBLIC_API_URL` (browser) when the API isn't on http://localhost:8000.

Without `RESEND_API_KEY`, the API doesn't send email: the sign-in link is in the API's log (`docker compose logs api`).

## Routes

| Route | Screen |
| --- | --- |
| `/` | Landing, with the URL box |
| `/build?url=` | Agent building itself; "Start chatting" once the home page is read |
| `/a/[agentId]/chat` | Private test chat |
| `/a/[agentId]` | Dashboard overview with "Finish setting up" |
| `/a/[agentId]/conversations` | Conversations, read one |
| `/a/[agentId]/leads` | Leads from the not-sure form |
| `/a/[agentId]/knowledge` | Pages learned, skipped or failed; Re-sync |
| `/a/[agentId]/customize` | Name, colour, greeting, position, starter questions; saves as you go |
| `/a/[agentId]/install` | Sign in, the install line, email to the developer, share link and QR |
| `/a` | Your agents (signed in) |
| `/c/[agentId]` | Public share page for the link and QR code |
