# Evaluation set

Every change to prompts, chunking, embeddings or models must pass this set before it merges. Any drop in the score blocks the change.

- `datasets/`: one file per test website, 40 to 100 real questions each, with the correct answer and the page it comes from. Include questions the site cannot answer: the right result for those is the "not sure" reply and lead capture.
- `run_eval.py` (week 2): asks every question, then scores correctness and faithfulness with Ragas or an LLM-as-judge script.

Targets: 80% correct by the end of week 2, 85% at launch, 90% by March 2027, and zero made-up answers.

Suggested row format (JSON Lines):

```json
{"question": "Do you deliver on Sundays?", "answer": "Yes, from 9 am to 1 pm.", "source": "https://example.com/delivery"}
```
