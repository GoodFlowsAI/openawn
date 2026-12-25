"""Count words in any language.

Most languages put spaces between words, Malayalam, Hindi and Arabic included.
Chinese, Japanese, Thai, Lao, Khmer and Burmese don't, so a whole sentence would
count as one word. For those scripts we count about one word per two characters
(a rough figure, good enough for the "too little text" check).
"""

import re

NO_SPACE_SCRIPTS = re.compile(
    "["
    "\u0e00-\u0eff"  # Thai, Lao
    "\u1000-\u109f"  # Burmese
    "\u1780-\u17ff"  # Khmer
    "\u3040-\u30ff"  # Hiragana, Katakana
    "\u3400-\u4dbf\u4e00-\u9fff"  # Chinese characters
    "]"
)


def count_words(text: str) -> int:
    count = 0
    for token in text.split():
        no_space_chars = len(NO_SPACE_SCRIPTS.findall(token))
        if no_space_chars:
            count += max(1, (no_space_chars + 1) // 2)
        elif any(char.isalnum() for char in token):
            count += 1  # skip tokens that are only punctuation, such as "-" or "|"
    return count
