"""Chunking: clean Markdown -> chunks of about 300 to 500 tokens, split by heading.

One context per file:

  split.py     the entry point: Markdown -> list[Chunk]; LangChain cuts long sections
  headings.py  split by heading, keeping every character (zero-width joiners included)
  pack.py      join small neighbouring sections, while under 300 tokens, up to 500
  tokens.py    count tokens with tiktoken o200k_base, which is fair to every language
  chunk.py     the Chunk dataclass: position, heading path, text, token count
"""
