# OpenAwn

**Your website's own support agent.**

OpenAwn is an open-source AI support agent for websites. Paste your website URL, and in about 5 minutes you get a chat widget that answers visitors' questions from your own content, with a link to the source page for every answer.

*Awn* (عون) is Arabic for "help". It also sounds like "own": an agent you own, run and control.

> **Status:** early development. The first public version is planned for January 2027. Star or watch the repo to follow along.

---

## Why OpenAwn

- **Live in 5 minutes.** Paste a URL, test a few questions, copy one script tag into your site.
- **Answers you can trust.** OpenAwn answers only from your website's content and cites the page it used. If it isn't sure, it says so instead of making things up.
- **Captures leads.** When a question can't be answered, OpenAwn asks for the visitor's name and contact details and emails them to you.
- **Open source and self-hostable.** Run it on your own server with one command, or use the hosted version by GoodFlows.
- **Multilingual.** Visitors can ask in their own language, including Hindi, Malayalam and Arabic.

## How it works

1. **Import:** OpenAwn reads your sitemap and turns your pages into searchable chunks.
2. **Retrieve:** for each question, it searches your content using keyword and meaning-based (hybrid) search, then re-ranks the best matches.
3. **Answer:** an AI model writes the answer using only those matches, with links to the source pages.
4. **Hand off:** if confidence is low, it captures the lead instead of guessing.

## Planned features (MVP)

- [ ] Website import from a sitemap (up to 200 pages), with manual re-sync
- [ ] Answer engine: hybrid search, re-ranking, cited answers, "not sure" fallback
- [ ] Embeddable chat widget (one script tag)
- [ ] Lead capture with email alerts
- [ ] Dashboard: create a bot, customise the widget, view conversations and leads
- [ ] Self-hosting with `docker compose up`

**Later:** PDF and document upload, scheduled re-sync, WordPress plugin, WhatsApp channel, actions such as bookings.

## Tech stack

| Part | Technology |
| --- | --- |
| Backend and AI engine | Python, FastAPI |
| Database and search | PostgreSQL with pgvector and full-text search |
| Dashboard | React, Next.js, Tailwind CSS |
| Chat widget | TypeScript in a Shadow DOM |
| AI models | Any provider through an API key; bring your own key |

## Self-hosting

Self-hosting instructions will be added with the first release. The goal is a single command:

```bash
docker compose up
```

## Contributing

OpenAwn is in early development, and contributions, ideas and feedback are welcome. Open an issue to report a bug, suggest a feature or discuss an idea.

## License

OpenAwn is licensed under the [GNU Affero General Public License v3.0](LICENSE) (AGPL-3.0).

You can use, modify and self-host OpenAwn for free, including for commercial purposes. If you modify it and offer it to others as a network service, you must make your modified source code available under the same licence.

---

Built by [GoodFlows](https://goodflows.ai), an open-source-first AI company from India.
