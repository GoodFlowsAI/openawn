"""Count tokens with tiktoken's o200k_base encoding.

Chunk sizes are measured in tokens. The older cl100k_base splits Indian and Arabic
scripts into far more tokens: on the same sentence it counted 4.6 times as many
tokens in Malayalam, 4.3 in Tamil, 3.3 in Hindi and 2.3 in Arabic as o200k_base
(English: 1.03). With it, a Malayalam chunk would hold a quarter of the text of an
English one. o200k_base keeps chunks about the same size in every language.

tiktoken downloads the encoding file the first time (about 3 MB) and caches it.
"""

from functools import cache

import tiktoken

ENCODING = "o200k_base"


@cache
def encoding() -> tiktoken.Encoding:
    return tiktoken.get_encoding(ENCODING)


def count_tokens(text: str) -> int:
    return len(encoding().encode(text, disallowed_special=()))
