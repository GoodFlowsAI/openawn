from app.rag.embeddings.batching import estimated_tokens, make_batches


def test_batches_keep_the_order_and_every_text() -> None:
    texts = [f"chunk {n}" for n in range(2500)]
    batches = make_batches(texts)
    assert [len(batch) for batch in batches] == [1000, 1000, 500]
    assert [text for batch in batches for text in batch] == texts


def test_a_batch_stays_under_the_token_limit() -> None:
    texts = ["x" * 40] * 10  # 40 bytes each
    batches = make_batches(texts, max_tokens=100)
    assert [len(batch) for batch in batches] == [2, 2, 2, 2, 2]


def test_a_text_over_the_limit_gets_a_batch_of_its_own() -> None:
    batches = make_batches(["short", "x" * 500, "short"], max_tokens=100)
    assert batches == [["short"], ["x" * 500], ["short"]]


def test_tokens_are_counted_high_for_every_script() -> None:
    # Bytes never undercount: Malayalam takes 3 bytes per letter.
    assert estimated_tokens("ഫീസ്") == 12
    assert estimated_tokens("fees") == 4


def test_no_texts_no_batches() -> None:
    assert make_batches([]) == []
