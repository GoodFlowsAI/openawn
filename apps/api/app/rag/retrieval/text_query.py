"""Turn a visitor's question into words for full-text search, in any language.

Full-text search uses the 'simple' config: no stemming and no stop-word list, so
every language is treated the same. Instead of a stop-word list per language, the
search drops words found in most of the agent's chunks ("the", "का", "ആണ്"): they
match everything and say nothing.
"""

import unicodedata

MAX_WORDS = 32
# A word in more than this share of the agent's chunks is too common to search for.
COMMON_SHARE = 0.4
# Below this many chunks the shares mean little, so every word is kept.
MIN_CHUNKS_FOR_SHARES = 20


def question_words(question: str) -> list[str]:
    """The question's words, lowercased, without punctuation, each once."""
    words: list[str] = []
    for raw in question.split():
        word = _trim(raw).lower()
        # "or" is websearch_to_tsquery's OR operator; a leading "-" means NOT.
        word = word.lstrip("-").replace('"', "")
        if word and word != "or" and word not in words:
            words.append(word)
    return words[:MAX_WORDS]


def rare_words(words: list[str], chunks_with: dict[str, int], total_chunks: int) -> list[str]:
    """Drop the common words, unless that would leave nothing to search for."""
    if total_chunks < MIN_CHUNKS_FOR_SHARES:
        return words
    rare = [word for word in words if chunks_with.get(word, 0) <= COMMON_SHARE * total_chunks]
    return rare or words


def or_query(words: list[str]) -> str:
    """Text for Postgres websearch_to_tsquery: any of the words may match.

    websearch_to_tsquery never raises a syntax error, whatever the visitor typed.
    """
    return " or ".join(words)


def _trim(word: str) -> str:
    """Strip punctuation and symbols from both ends: "fees?", "«رسوم»", "फीस।"."""
    start, end = 0, len(word)
    while start < end and _is_punctuation(word[start]):
        start += 1
    while end > start and _is_punctuation(word[end - 1]):
        end -= 1
    return word[start:end]


def _is_punctuation(char: str) -> bool:
    return unicodedata.category(char)[0] in "PS"
