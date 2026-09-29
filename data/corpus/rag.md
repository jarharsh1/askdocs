# Retrieval-Augmented Generation (RAG)

## The problem it solves
A large language model (LLM) only knows what it saw during training. It doesn't
know your private documents, and it can "hallucinate" — state wrong facts
confidently. RAG fixes this by giving the model the relevant source text at
question time.

## The three letters
- **Retrieval** — find the passages from your documents most relevant to the
  question.
- **Augmented** — inject those passages into the prompt as context.
- **Generation** — the LLM writes an answer grounded in that context, and cites it.

## How the pipeline works
1. **Ingestion (once):** load documents, split them into overlapping *chunks*,
   convert each chunk into an *embedding* (a numeric vector), and store the
   vectors in a vector database.
2. **Query (every question):** embed the question, search the vector database
   for the nearest chunks, then send question + chunks to the LLM.

## Key ideas
- **Embeddings** place text as points in space; similar meanings are near each
  other, so "search by meaning" becomes "find the nearest points".
- **Chunking** keeps passages small enough to be precise and to fit the prompt.
- **Grounding** — instructing the model to answer only from the provided context
  — is what makes answers trustworthy and verifiable.

## Retrieval strategies
- **Dense / semantic** search uses embedding similarity (meaning-based).
- **Sparse / lexical** search (e.g. BM25) matches exact keywords.
- **Hybrid** search combines both.
