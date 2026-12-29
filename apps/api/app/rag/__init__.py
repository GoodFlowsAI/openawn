"""The answer engine, one file per step, so each step can be debugged on its own.

Planned files, in pipeline order:
  loaders/       find a site's pages and fetch them safely (find_pages.py is the entry
                 point); LangChain parses sitemaps there and splits text in chunking
  cleaning/      HTML -> clean Markdown with headings; strips menus, footers and cookie
                 banners (clean_page.py is the entry point)
  chunking/      split by heading, about 300 to 500 tokens, small overlap (split.py is the
                 entry point); the caller stores each chunk with its page URL and title
  embeddings/    one multilingual model, query and document modes in the same vector space
                 (voyage.py; fake.py for tests)
  retrieval.py   pgvector similarity merged with PostgreSQL full-text search
  rerank.py      local cross-encoder, top 20 chunks down to the best 4 or 5
  confidence.py  below the threshold, do not answer: hand over to lead capture
  answer.py      prompt, citations, visitor's language, streaming

Rules are in CLAUDE.md under "RAG pipeline rules". No change here ships without
passing the evaluation set in /eval.
"""
