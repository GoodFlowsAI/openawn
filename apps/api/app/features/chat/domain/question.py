"""A visitor's question: what is accepted, and what is searched for."""

MAX_CHARS = 1000
# A follow-up this short ("and on Saturday?") is searched together with the
# question before it, so search knows what it is about.
SHORT_FOLLOW_UP_WORDS = 4


class EmptyQuestionError(ValueError):
    pass


def clean_question(text: str) -> str:
    question = " ".join(text.split())
    if not question:
        raise EmptyQuestionError("Ask a question")
    return question[:MAX_CHARS]


def search_text(question: str, earlier_questions: list[str]) -> str:
    if earlier_questions and len(question.split()) <= SHORT_FOLLOW_UP_WORDS:
        return f"{earlier_questions[-1]} {question}"
    return question
