# OpenAwn design spec

The chosen design is **Ink & Lime, instant agent**. Build the UI from this file. The visual reference is the "Ink & Lime · instant agent" page of the [OpenAwn product design canvas](https://claude.ai/artifact/SGbC7iorkePBRPke8VnU5s). The landing page lives on the canvas page "Ink & Lime · step-by-step".

## The idea in one line

Paste a URL and you are chatting with your own agent in seconds. No account, no card and no questions come first. Sign-in happens only when the owner puts the agent on their site.

## Principles

1. **Value before forms.** The first screen after the URL is a working agent, not a settings page.
2. **Defaults, not questions.** We pick the name, colour, greeting, language and "not sure" behaviour from the site. Everything is changeable later.
3. **One required step.** After the test chat, "Add to your site" is the only required step. The dashboard shows it everywhere until it is done.
4. **Never a dead end.** Every screen shows the next step: "Start chatting", "Add to your site", "Watching for it".
5. **Trust is visible.** Every answer shows its source. When the agent isn't sure, it says so and captures the lead.

## User flow

| # | Step | Screen | Target time | Notes |
| --- | --- | --- | --- | --- |
| 1 | Paste your URL | Landing (`/`) | ~5 s | One field in the hero. No sign-up, no form. |
| 2 | Agent builds itself | Building (`/build`) | Under 20 s | Reads the home page first, sets defaults, keeps learning the rest in the background. "Start chatting" appears as soon as the home page is read. |
| 3 | Chat with it | Test chat (`/a/:agentId/chat`) | Instant | Private test chat. "Add to your site" stays in the top bar and side panel. |
| 4 | Add to your site | Add to your site (`/a/:agentId/install`) | ~30 s | Sign in (Google or email link) to save the agent, then copy one line, email the developer, or share a link and QR code. |
| 5 | Answers and leads | Dashboard (`/a/:agentId`) | Ongoing | Overview with a "Finish setting up" list until the agent is live. |

**Defaults picked so nothing is asked up front**

| Setting | Default |
| --- | --- |
| Name | From the site title, for example "Lumen Assistant" |
| Colour | The main colour of the site's logo |
| Greeting | Written from the home page |
| Reply language | The visitor's own language |
| When it isn't sure | Ask for name and phone, then email the lead to the owner |
| Position | Bottom right |

**Visitor flow:** visitor asks, then OpenAwn searches the site, then checks confidence. If confident, it answers in the visitor's language with a source link. If not, it says so, asks for name and phone, and emails the lead to the owner within a minute.

## Design tokens

### Colour

Use CSS variables and switch themes with `[data-theme="dark"]` (also follow `prefers-color-scheme` by default).

| Token | Light | Dark | Use |
| --- | --- | --- | --- |
| `--bg` | `#F6F7F2` | `#0E1411` | Page background |
| `--surface` | `#FFFFFF` | `#161E1A` | Cards, panels, inputs on dark |
| `--surface-2` | `#EEF0E8` | `#121A16` | Top bars, sidebars, subtle fills |
| `--border` | `#DCE1D5` | `#26302B` | All 1 px borders and dividers |
| `--text` | `#0E1411` | `#F3F5F1` | Primary text |
| `--muted` | `#56615B` | `#A7AFAA` | Secondary text, labels |
| `--accent` | `#C8F051` | `#C8F051` | Primary buttons, user chat bubbles, progress, badges |
| `--on-accent` | `#0E1411` | `#0E1411` | Text and icons on `--accent` |
| `--accent-soft` | `#EAF6C8` | `#22301F` | Soft badges, active nav item, icon tiles |
| `--accent-text` | `#4A6B12` | `#C8F051` | Accent-coloured text and links |
| `--field` | `#FFFFFF` | `#0E1411` | Input backgrounds |
| `--bot-bubble` | `#EEF0E8` | `#222B26` | Bot chat bubbles inside the app |
| `--code-bg` | `#0E1411` | `#070B09` | Code blocks |
| `--code-text` | `#C8F051` | `#C8F051` | Code text |

**Contrast rule:** never put lime (`#C8F051`) text on a light background, because it fails contrast. In light mode use `--accent-text` (`#4A6B12`) for accent text and links. Lime is a fill colour in light mode.

```css
:root {
  --bg: #F6F7F2; --surface: #FFFFFF; --surface-2: #EEF0E8; --border: #DCE1D5;
  --text: #0E1411; --muted: #56615B; --accent: #C8F051; --on-accent: #0E1411;
  --accent-soft: #EAF6C8; --accent-text: #4A6B12; --field: #FFFFFF;
  --bot-bubble: #EEF0E8; --code-bg: #0E1411; --code-text: #C8F051;
}
[data-theme="dark"] {
  --bg: #0E1411; --surface: #161E1A; --surface-2: #121A16; --border: #26302B;
  --text: #F3F5F1; --muted: #A7AFAA; --accent-soft: #22301F; --accent-text: #C8F051;
  --field: #0E1411; --bot-bubble: #222B26; --code-bg: #070B09;
}
```

### Typography

- **Headings:** Space Grotesk, weight 600, letter-spacing `-0.03em` (`-0.04em` for the landing hero), line-height 1.04 to 1.12.
- **Body and UI:** Inter, weights 400, 500 and 600, line-height 1.5 to 1.6.
- **Code:** `ui-monospace, Menlo, monospace`, 13.5 px.
- Load both fonts from Google Fonts (Space Grotesk 500 and 600; Inter 400, 500 and 600), or self-host them for the self-hosted build.

| Style | Size | Font |
| --- | --- | --- |
| Landing hero | 62 px | Space Grotesk 600 |
| Flow and section titles | 36 to 44 px | Space Grotesk 600 |
| Page title (app) | 30 px | Space Grotesk 600 |
| Stat number | 32 px | Space Grotesk 600 |
| Card title | 18 to 22 px | Space Grotesk 600 |
| Lead paragraph | 19 px | Inter 400 |
| Body and inputs | 15 px | Inter 400 |
| UI text, table cells | 14 px | Inter 400 and 600 |
| Labels, helper text | 13 px | Inter 400 and 600 |
| Small print, pills | 12 px | Inter 600 |

### Shape and spacing

| Token | Value | Use |
| --- | --- | --- |
| Radius, button | 10 px | Buttons, nav items |
| Radius, input | 12 px | Inputs, selects, segmented controls |
| Radius, card | 16 px | Cards and panels |
| Radius, widget | 18 px | The chat widget panel |
| Radius, pill | 999 px | Badges, chips, status pills, launcher |
| Spacing | 8 px grid | Gaps of 8, 10, 12, 16, 20, 24 |
| Card padding | 22 to 28 px | |
| Page container | max-width 1180 to 1200 px, 24 to 28 px side padding | |
| Button height | 44 px (46 to 52 px for hero) | Touch targets are never under 44 px |
| Borders | 1 px `--border` | No shadows inside the app |
| Shadow | Only the floating widget: `0 16px 40px rgba(10,20,16,0.18)` | |

## Components

- **Button.** Primary: `--accent` fill, `--on-accent` text, 600 weight, optional trailing arrow icon. Secondary: transparent, 1 px `--border`, `--text`. Height 44 px, padding 0 20 px, radius 10 px.
- **Input.** 44 px high, radius 12, 1 px `--border`, `--field` background, 15 px text, optional 18 px leading icon. Always has a `<label>` (visually hidden is fine).
- **Card.** `--surface`, 1 px `--border`, radius 16, padding 22 to 28.
- **Status pill.** "Not on your site yet" (neutral or warning tone) until the script is detected, then "Live on example.com" with a dot in `--accent-text` on `--accent-soft`.
- **Sidebar nav (dashboard).** Width 220 to 260 px on `--surface-2`. Items: Overview, Conversations, Leads, Not sure, Knowledge, Customize, Add to your site, Settings. Active item: `--accent-soft` background, `--accent-text` icon. Counts as lime pills. At phone width it stacks above the content.
- **Stat card.** Label 13 px `--muted`, value 32 px Space Grotesk, helper 13 px `--muted`.
- **Checklist ("Finish setting up").** Rows with a done or pending marker, title, one-line helper and an action. "Add to your site" is the only required item and is visually emphasised.
- **Code block with copy.** `--code-bg`, `--code-text`, radius 14, padding 18 by 20, horizontal scroll, "Copy code" button.
- **Icons.** Simple 24 px stroke icons (2 px stroke, round caps). No emoji.

## The chat widget (on the customer's site)

The widget is always light, because it sits on the customer's website, and it uses the agent's colour (default: the site's logo colour).

- **Launcher:** pill, 52 px high, agent colour fill, chat icon plus "Ask Lumen" style label. Bottom right by default, left as an option.
- **Panel:** 340 to 380 px wide, white, 1 px `#E2E7E4` border, radius 18, the floating shadow above.
- **Header:** agent colour fill; round icon; name (15 px, bold) and "Answers from example.com" (12 px).
- **Messages:** visitor bubbles in the agent colour with radius 16 16 4 16; bot bubbles `#F0F3F1` with `#17201B` text and radius 16 16 16 4; 14 px text.
- **Source chip** under every grounded answer: link icon plus "Source: page title", 12 px, 600 weight, pill.
- **Not sure state:** bot says it isn't sure and doesn't want to guess, then shows name and phone inputs (38 px) and a "Request a call" button in the agent colour.
- **Input bar:** "Ask a question…" with a round send button. Footer "Powered by OpenAwn" (11 px, removable on paid plans).
- The widget must stay under 30 KB, render in a Shadow DOM and load with `defer`.

## Screens

### Landing (`/`)
Reference: "Ink & Lime · Landing" artboards. Nav (logo, How it works, Features, Open source, Docs, Star on GitHub, Start free). Hero: open-source badge, headline "Your website’s own support agent.", one-paragraph lead, URL input with globe icon and "Build my agent" button, three ticks (No sign-up to try, Live in about 5 minutes, Answers with sources). Right side: a live widget showing a cited answer and the not-sure lead form. Then: "Three steps, about five minutes", "Built to be trusted with real customers" (sources, honest when unsure, visitors' language, yours to own), open-source band with `git clone` and `docker compose up`, lime call-to-action band, footer.

### Building (`/build?url=`)
Top bar: logo, the site domain, "Need help?". Left: "Ready in seconds, no sign-up" badge; title "Building your agent for example.com"; a short explanation that defaults are picked and can be changed later; a three-item live checklist: read the home page (shows the site title found), set sensible defaults (name, colour from logo, greeting), learning the rest of the site (x of y pages, continues in the background). Primary button "Start chatting" enabled as soon as the home page is read, with the note that it can already answer from what it has read. Right: the widget as it will appear, with its greeting, two suggested questions and three small notes (name from the site title, colour from the logo, replies in the visitor's language).

### Test chat (`/a/:agentId/chat`)
Top bar: logo, agent name, "Not on your site yet" pill, Dashboard link, primary "Add to your site". Main: title "Your agent is ready. Ask it anything." and a note that the test chat is private. A full-size chat with the widget's look: cited answer with source chip, a not-sure answer with the lead form and the note "On your site, this lead is emailed to you". "Try asking:" suggestion chips, including one in Malayalam to show multilingual answers. Side panel: "Happy with it? Put it on your site" card with "Add to your site" (sign-in only happens there) and "Works with WordPress, Shopify, Wix and any HTML site"; "Set up for you" summary of the defaults with a Customize link; "Still learning: x of y pages".

### Dashboard overview (`/a/:agentId`)
Sidebar as above. A banner while not live: "Not on your site yet. Visitors can’t reach your agent until you add it." with "Add to your site". "Finish setting up" checklist (for example 2 of 5 done): agent built (pages learned, test questions asked), sensible defaults set, **Add it to your site** (required), check the name and greeting (optional), add answers it wasn't sure about (optional, links to review). "Your agent" card with a preview, "Open test chat" and "Change look". Stats: Conversations, Leads captured, Answered with a source, Not sure, each with an empty-state helper before launch ("starts once it’s on your site").

### Customize (`/a/:agentId/customize`)
Title "Customize", "Changes save as you go", and "Add to your site" while not live. Note: "We set these up from your site so you didn't have to." Fields: Name; Colour swatches (shows "picked from your logo"); Greeting; Position (Right or Left segmented control); Reply language (default automatic); When it isn't sure (default ask for name and phone); Starter questions (removable chips plus Add). Right side: a live preview of the widget on the customer's site.

### Add to your site (`/a/:agentId/install`)
Title "Add to your site" with the "Not on your site yet" pill and "About 30 seconds". Numbered cards:
1. **Save your agent.** Sign in so the agent stays yours and leads reach the inbox. "Continue with Google" and "Continue with email" (one-time email link, no passwords). The only time we ask.
2. **Paste one line before `</body>`.** The script snippet with "Copy code" and guide links for WordPress, Shopify, Wix and Webflow.
3. **Or send it to your developer.** Email field and Send; we email the line and a short how-to.
4. **No access to the website? Share a link.** The agent's own page link (for example `openawn.goodflows.ai/c/lumen`) with "Copy link", a QR code and "Download QR code", for WhatsApp Business profiles, Instagram bios, Google Business listings and print.

Side card "Watching for it": pulsing dot; the page turns green and emails the owner as soon as the agent is detected on the site; notes that the test chat and settings carry over and the look can be changed later.

### Share page (`/c/:slug`), new
A full-page version of the widget on a plain page with the business name, the agent's greeting and starter questions. Same answer and lead-capture behaviour as the widget. Needed for the share link and QR code.

## States to design for

- **Loading:** Building screen steps show done, in progress (pulsing) and waiting.
- **Not live vs live:** the status pill, banner and checklist change once the script is detected.
- **Empty stats before launch:** show zeros with a helper line, never blank cards.
- **Crawl problems:** pages skipped (for example legal pages) are listed as skipped, not as errors.
- **Not sure:** always the honest message plus lead capture, never a guessed answer.

## Responsive and accessibility

- Every page works at phone width: flex rows wrap, the sidebar stacks above content, tables scroll inside their box.
- Text contrast at least 4.5:1 in both themes (see the contrast rule above).
- Real `<button>`, `<a href>` and `<input>` with `<label>`; `aria-label` on icon-only buttons; decorative SVGs `aria-hidden="true"`.
- Visible focus ring: 2 px outline in `--accent-text` with 2 px offset.
- Animations (the pulsing dots) stop under `prefers-reduced-motion: reduce`.

## Decisions taken from the competitor teardown (December 2026)

- Chatbase, SiteGPT, Botsonic, DocsBot, Tidio and Boei all start with an account in their setup guides. OpenAwn starts with a working agent and asks for sign-in only at install.
- **Adopted:** a share link and QR code (Boei offers a direct link and QR code); email-link sign-in with no passwords (SiteGPT); a WordPress plugin that needs only the agent ID (SiteGPT), planned for v1.1; a setup checklist that turns into the results overview once live (Tidio).
- **Avoided:** onboarding questions and a plan picker before the first answer (Chatbase), a card for the trial (SiteGPT), model and privacy choices before any content (DocsBot).

## Open decisions

- Widget script host: the canvas shows both `openawn.goodflows.ai/widget.js` and `cdn.openawn.com/w.js`. Pick one before building the install screen.
- Share page address format (`/c/:slug` is a placeholder).
