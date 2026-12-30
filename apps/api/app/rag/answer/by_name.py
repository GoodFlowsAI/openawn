"""The answer model for a model name such as "claude-haiku-5-5" (the LLM_MODEL setting).

"fake" gives FakeModel: no key, no cost, quotes its first source. It lets the chat
run end to end in local development and in the docker compose check.
"""

from app.rag.answer.claude import ClaudeModel
from app.rag.answer.fake import FakeModel
from app.rag.answer.model import AnswerModel, AnswerModelError


def answer_model_for(model_name: str, api_key: str) -> AnswerModel:
    if model_name == "fake":
        return FakeModel()
    if model_name.startswith("claude-"):
        if not api_key:
            raise AnswerModelError(f"{model_name} needs LLM_API_KEY")
        return ClaudeModel(api_key, model_name)
    raise AnswerModelError(f"Unknown answer model {model_name!r}")
