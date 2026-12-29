"""The entry point: clean Markdown -> chunks.

1. Split by heading (#, ##, ###, ####): headings.py. Each section keeps its heading
   line and knows its heading path.
2. A section over 500 tokens is cut into pieces of up to 500 tokens with about 50
   tokens of overlap, by LangChain's RecursiveCharacterTextSplitter. It cuts at
   paragraphs first, then lines, then sentence ends in several scripts, then spaces,
   so a word is never cut in half.
3. Small neighbouring sections are joined while under 300 tokens, up to 500 (pack.py).
"""

from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.rag.chunking.chunk import Chunk
from app.rag.chunking.headings import split_by_heading
from app.rag.chunking.pack import Piece, pack
from app.rag.chunking.tokens import ENCODING, count_tokens

MIN_TOKENS = 300
MAX_TOKENS = 500
OVERLAP_TOKENS = 50
# Where a long section may be cut, best first. Sentence ends in Latin scripts, Hindi
# and Bengali (।), Arabic (؟ ،), Chinese and Japanese (。！？). Then spaces, then
# characters (only reached in scripts written without spaces, such as Thai).
CUT_AT = [
    "\n\n", "\n", ". ", "? ", "! ", "। ", "؟ ", "، ", "。", "！", "？", "; ", ", ", " ", "",
]  # fmt: skip


def split_into_chunks(markdown: str) -> list[Chunk]:
    pieces: list[Piece] = []
    for section in split_by_heading(markdown):
        piece = Piece(section.headings, section.text, count_tokens(section.text))
        pieces.extend(cut_if_too_long(piece))
    packed = pack(pieces, MIN_TOKENS, MAX_TOKENS)
    return [
        Chunk(
            position=position,
            heading=" > ".join(piece.headings) or None,
            text=piece.text,
            token_count=count_tokens(piece.text),
        )
        for position, piece in enumerate(packed)
    ]


def cut_if_too_long(section: Piece) -> list[Piece]:
    if section.token_count <= MAX_TOKENS:
        return [section]
    splitter = RecursiveCharacterTextSplitter.from_tiktoken_encoder(
        encoding_name=ENCODING,
        chunk_size=MAX_TOKENS,
        chunk_overlap=OVERLAP_TOKENS,
        separators=CUT_AT,
        keep_separator="end",  # a sentence keeps its full stop
    )
    pieces = []
    for text in splitter.split_text(section.text):
        text = text.strip()
        if text:
            pieces.append(Piece(section.headings, text, count_tokens(text)))
    return pieces
