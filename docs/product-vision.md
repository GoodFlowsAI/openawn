# OpenAwn: product vision and MVP roadmap

As of 2026-12-17. Owner: Anaz (founder, GoodFlows).

## Vision

Every website answers its visitors instantly and correctly, in their own language, with an agent the owner fully controls.

**Mission:** make a support agent that anyone can set up in 5 minutes, trust with real customers, and run on their own terms.

**Positioning:** OpenAwn is the open-source website support agent: paste your URL, get a cited answer bot in 5 minutes, and self-host it free whenever you want.

**Why we win:** several hosted tools already sell a website chatbot for about $19 a month (Botsonic, Boei, LetsAsk.AI, ChatBot.com), so price alone wins nothing. OpenAwn combines three things they don't:

1. Open source and self-hostable, with no lock-in.
2. Answer quality you can prove: cited answers and a tested evaluation set.
3. Built for India first: rupee pricing, UPI, and answers in Hindi, Malayalam and Arabic.

| OpenAwn is | OpenAwn is not (yet) |
| --- | --- |
| A support agent trained on one website's content | A general chatbot that answers anything |
| A widget added with one script tag | A full helpdesk or live-chat inbox |
| Open source, with a paid managed cloud | A closed SaaS with no exit |
| A way to answer questions and capture leads | A sales or booking agent that takes actions |

## Who it is for

The product is general-purpose. First outreach tests several segments in parallel (education businesses, restaurants, tech companies), then focuses on whichever responds best.

**Riskiest assumption:** small businesses will pay monthly for a website chat agent, even though many of their enquiries happen on WhatsApp and phone. Test: 50 personalised messages with a demo bot built on the prospect's own website; pass = 5 demo calls and 2 paid pilots by the end of week 4.

## Core user flows

**Owner setup (under 5 minutes):**

1. Owner lands on the OpenAwn site and clicks "Try it on your website".
2. Pastes their URL and signs in with Google or an email link.
3. OpenAwn reads the sitemap and imports up to 200 pages, with a progress bar.
4. Owner asks 3 test questions in a preview chat and sees cited answers.
5. Owner copies one script tag into the site and the widget goes live.

**Visitor chat (first words within about 1 to 3 seconds):**

1. Visitor opens the widget and asks a question in any language.
2. OpenAwn searches the site's content and checks confidence.
3. If confident: answers in the visitor's language with source links.
4. If not: says it isn't sure and asks for name and phone or email.
5. Owner gets an email with the lead and question, and sees the chat in the dashboard.

## Architecture

- Widget and dashboard call one FastAPI backend.
- A Python worker crawls, chunks, embeds, re-syncs and sends lead emails, using a PostgreSQL job queue.
- PostgreSQL stores everything: accounts, bots, chunks with vectors (pgvector) and full-text indexes, conversations, leads, jobs.
- AI models (embeddings, LLM) are rented by API; re-ranking runs locally with a small cross-encoder.
- Scaling path: a Go gateway in front of the Python engine when traffic grows.

## Roadmap

| Week | Dates | Milestone | Exit gate |
| --- | --- | --- | --- |
| 0 | Dec 19 to 20 | Set up repo, close decisions, write the evaluation set | 40-question evaluation set written |
| 1 | Dec 21 to 27 | Content in: crawler, chunking, embeddings | 200-page site imported in under 2 minutes |
| 2 | Dec 28 to Jan 3 | Answers out: hybrid search, re-ranking, citations, fallback | 80% correct, no made-up answers |
| 3 | Jan 4 to 10 | Widget, streaming, lead capture, rate limits | Works on 3 real sites, desktop and mobile |
| 4 | Jan 11 to 17 | Dashboard and 5-minute setup | A stranger sets up in under 5 minutes; 2 paid pilots agreed |
| 5 | Jan 18 to 24 | Deploy, landing page with demo bot, self-host guide | 3 pilot customers live |
| 6 | Jan 25 to 31 | Fix top pilot issues, launch, first payments | All launch criteria met |

**After the MVP:**

| Release | When | Trigger | What ships |
| --- | --- | --- | --- |
| v1.1 | Feb to Mar 2027 | MVP launched, 3+ pilots live | PDF upload, weekly auto re-sync, Razorpay subscriptions, unanswered-questions report, WordPress plugin, remove branding |
| v1.2 | Apr to Jun 2027 | 10 paying customers | WhatsApp channel, agency accounts, Hindi and Malayalam landing pages, referrals |
| v2 | From Jul 2027 | 25 paying customers or ₹50,000 MRR | International payments (US, UK, UAE), Arabic right-to-left widget, actions such as bookings, human handoff inbox, team seats |

## Unit economics (estimates)

- AI cost per answer: about ₹0.05 to ₹0.10 with a low-cost model (about 3,000 tokens in, 300 out).
- Embeddings: under $1 a month at 30,000 questions; document embedding is a one-time cost per site.
- Hosting at 1,000 chats a day: mostly within Cloud Run's free tier; total running cost about $15 to $50 a month, almost all of it the LLM.

## Success metrics (target by end of March 2027)

| Metric | Target |
| --- | --- |
| Paying customers | 10 |
| Setup completion (URL entered to widget live) | 60% |
| Answer accuracy on the evaluation set | 90% |
| Leads captured per customer per month | 20 |
| GitHub stars | 500 |
| Monthly churn | Under 10% |
