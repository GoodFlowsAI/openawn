"""Split many texts into API calls that stay under the provider's limits.

Voyage takes up to 1,000 texts and 320,000 tokens per call (its docs, as read for the
week-1 plan). We can't count Voyage's tokens without its tokenizer, so we count UTF-8
bytes instead: a token is never shorter than one byte, so bytes are a safe upper bound.
"""

MAX_TEXTS = 1000
MAX_TOKENS = 320_000


def estimated_tokens(text: str) -> int:
    return len(text.encode("utf-8"))


def make_batches(
    texts: list[str], max_texts: int = MAX_TEXTS, max_tokens: int = MAX_TOKENS
) -> list[list[str]]:
    """Consecutive batches, in order. A single text over max_tokens gets a batch of its own
    (the provider then decides; our chunks are about 500 tokens, far below any limit)."""
    batches: list[list[str]] = []
    current: list[str] = []
    current_tokens = 0
    for text in texts:
        tokens = estimated_tokens(text)
        if current and (len(current) >= max_texts or current_tokens + tokens > max_tokens):
            batches.append(current)
            current, current_tokens = [], 0
        current.append(text)
        current_tokens += tokens
    if current:
        batches.append(current)
    return batches
