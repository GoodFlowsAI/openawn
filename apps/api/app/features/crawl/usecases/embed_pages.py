"""Embed the chunks of several pages in one call to the embedder.

Each chunk is embedded with its page title on the first line, so a chunk that says
"Fees are paid every quarter" is also found for questions about the school's name.
The title is not saved into the chunk's text.
"""

from dataclasses import replace

from app.features.crawl.domain.page import ChunkToSave, PageToSave
from app.features.crawl.usecases.read_page import ReadPage
from app.rag.chunking.chunk import Chunk
from app.rag.embeddings.embedder import Embedder


async def embed_pages(embedder: Embedder, reads: list[ReadPage]) -> list[PageToSave]:
    texts = [embedding_text(read.page.title, chunk) for read in reads for chunk in read.chunks]
    vectors = iter(await embedder.embed_documents(texts) if texts else [])
    pages = []
    for read in reads:
        chunks = tuple(
            ChunkToSave(chunk.position, chunk.heading, chunk.text, chunk.token_count, next(vectors))
            for chunk in read.chunks
        )
        pages.append(replace(read.page, chunks=chunks))
    return pages


def embedding_text(title: str | None, chunk: Chunk) -> str:
    return f"{title}\n\n{chunk.text}" if title else chunk.text
