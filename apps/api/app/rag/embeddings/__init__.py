"""Embeddings: text -> vectors, with separate modes for documents and questions.

One context per file:

  embedder.py  the interface every embedder follows, and the 1024-dimension rule
  voyage.py    Voyage's API (voyage-4 by default), called with httpx2
  batching.py  split many texts into calls that stay under the provider's limits
  retry.py     wait and try again on 429 and 5xx answers
  fake.py      fixed vectors for tests: no network, no cost
  by_name.py   the embedder for a model name such as "voyage-4/1024"

Document and query vectors from one model share a vector space; vectors from two
models don't. So an agent records the model its chunks came from (agents.embedding_model)
and a new model means embedding that agent's chunks again.
"""
