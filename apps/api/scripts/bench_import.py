"""Time a site import, stage by stage, without touching the database.

    make bench URL=https://example.com                         # fake vectors, no cost
    make bench URL=https://example.com EMBED=voyage-4/1024     # real Voyage calls (paid)

Stages: find pages (home page, robots.txt, sitemaps), fetch, clean, chunk, embed.
Saving to Postgres is not timed here (the worker tests cover it). The 5-minute rule
(CLAUDE.md, Principle 1) is about this whole run plus saving.
"""

import argparse
import asyncio
import os
import sys
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field

from app.rag.chunking.split import split_into_chunks
from app.rag.cleaning.clean_page import clean_page
from app.rag.embeddings.by_name import embedder_for
from app.rag.loaders.fetch import Fetcher
from app.rag.loaders.find_pages import find_pages
from app.rag.loaders.http_client import make_client

BATCH = 1000  # texts per embedding call, as in the import


@dataclass
class Report:
    seconds: dict[str, float] = field(default_factory=dict)
    counts: dict[str, int] = field(default_factory=dict)

    @contextmanager
    def stage(self, name: str) -> Iterator[None]:
        started = time.monotonic()
        try:
            yield
        finally:
            self.seconds[name] = time.monotonic() - started

    def lines(self) -> list[str]:
        total = sum(self.seconds.values())
        rows = [f"{name:<14} {seconds:7.1f} s" for name, seconds in self.seconds.items()]
        rows.append(f"{'total':<14} {total:7.1f} s")
        rows += [f"{name:<14} {count:7d}" for name, count in self.counts.items()]
        return rows


async def bench(url: str, model: str, trusted_hosts: frozenset[str] = frozenset()) -> Report:
    report = Report()
    embedder = embedder_for(model, os.environ.get("EMBEDDING_API_KEY", ""))
    async with make_client(trusted_hosts) as client:
        fetcher = Fetcher(client, trusted_hosts)
        with report.stage("find pages"):
            found = await find_pages(fetcher, url)
        with report.stage("fetch"):
            others = found.page_urls[1:]
            results = [found.home, *await fetcher.fetch_pages(others, found.site_url)]
    ok = [result for result in results if result.status == "ok" and result.text]

    with report.stage("clean"):
        cleaned = [clean_page(result.text or "") for result in ok]
    usable = [page for page in cleaned if not page.too_little_text]
    with report.stage("chunk"):
        chunks = [chunk for page in usable for chunk in split_into_chunks(page.text)]
    with report.stage("embed"):
        texts = [chunk.text for chunk in chunks]
        for start in range(0, len(texts), BATCH):
            await embedder.embed_documents(texts[start : start + BATCH])

    report.counts = {
        "pages found": found.found,
        "pages fetched": len(results),
        "fetched ok": len(ok),
        "usable": len(usable),
        "chunks": len(chunks),
        "tokens": sum(chunk.token_count for chunk in chunks),
    }
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("url", help="the site, for example https://example.com")
    parser.add_argument("--embed", default="fake/1024", help="model name; default fake/1024")
    parser.add_argument(
        "--allow-local", action="store_true", help="allow 127.0.0.1 (for a local test site)"
    )
    args = parser.parse_args(argv)
    trusted = frozenset({"127.0.0.1", "localhost"}) if args.allow_local else frozenset()
    report = asyncio.run(bench(args.url, args.embed, trusted))
    print(f"Import benchmark: {args.url} (embeddings: {args.embed})")
    print("\n".join(report.lines()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
