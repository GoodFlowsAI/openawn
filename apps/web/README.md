# OpenAwn web app

Next.js, React and Tailwind CSS: the landing page, the setup flow and the dashboard, in one app. Licence: AGPL-3.0 (see the root `LICENSE`).

Not created yet. Scaffold it when the widget and dashboard work starts (weeks 3 and 4 in the roadmap in `docs/product-vision.md`) with `create-next-app` (App Router, TypeScript, Tailwind), then add a root `pnpm-workspace.yaml` listing `apps/web` and `apps/widget`.

Follow `docs/design.md` for every screen. Design tokens for light and dark are ready in `styles/tokens.css`.

## Routes (from docs/design.md)

| Route | Screen |
| --- | --- |
| `/` | Landing, with the URL box |
| `/build?url=` | Agent building itself |
| `/a/[agentId]/chat` | Private test chat |
| `/a/[agentId]` | Dashboard overview with "Finish setting up" |
| `/a/[agentId]/customize` | Customize |
| `/a/[agentId]/install` | Add to your site |
| `/c/[slug]` | Public share page for the link and QR code |
