import numpy as np
from functools import lru_cache
from sentence_transformers import SentenceTransformer


@lru_cache(maxsize=1)
def load_model():
    return SentenceTransformer(
        "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    )


def chunk_text(text, model, overlap=20):
    """Split text into overlapping chunks within the model limit."""

    if not text.strip():
        return []

    tokenizer = model.tokenizer
    limit = model.max_seq_length

    max_tokens = (
        limit
        - tokenizer.num_special_tokens_to_add(pair=False)
    )

    if max_tokens <= 0 or overlap < 0:
        raise ValueError("Invalid chunk configuration")

    tokens = tokenizer.encode(
        text,
        add_special_tokens=False,
        truncation=False,
        verbose=False
    )

    if len(tokens) <= max_tokens:
        return [text]

    chunks = []
    start = 0

    while start < len(tokens):
        end = min(start + max_tokens, len(tokens))

        while end > start:
            chunk = tokenizer.decode(
                tokens[start:end],
                skip_special_tokens=True
            )

            actual_tokens = tokenizer.encode(
                chunk,
                add_special_tokens=True,
                truncation=False,
                verbose=False
            )

            if len(actual_tokens) <= limit:
                break

            end -= 1

        if end <= start:
            raise ValueError("Unable to create a valid chunk")

        chunks.append(chunk)

        if end == len(tokens):
            break

        start = max(start + 1, end - overlap)

    return chunks


def embed_documents(texts, model):
    """Generate normalized document embeddings from chunks."""

    all_chunks = []
    document_sizes = []

    for text in texts:
        chunks = chunk_text(text, model)

        if not chunks:
            chunks = [""]

        all_chunks.extend(chunks)
        document_sizes.append(len(chunks))

    embeddings = model.encode(
        all_chunks,
        batch_size=32,
        normalize_embeddings=True,
        show_progress_bar=False
    )

    documents = []
    start = 0

    for size in document_sizes:
        end = start + size

        embedding = np.mean(
            embeddings[start:end],
            axis=0
        )

        norm = np.linalg.norm(embedding)

        if norm > 0:
            embedding = embedding / norm

        documents.append(embedding)
        start = end

    return np.asarray(documents)


def semantic_match(project_text, offers):
    """Rank funding opportunities using semantic similarity."""

    results = offers.copy()

    if results.empty or not project_text.strip():
        results["score"] = 0.0
        return results

    descriptions = (
        results["titre"].fillna("").astype(str) + " " +
        results["resume"].fillna("").astype(str) + " " +
        results["mots_cles"].fillna("").astype(str)
    )

    model = load_model()

    project_embedding = embed_documents(
        [project_text], model
    )

    funding_embeddings = embed_documents(
        descriptions.tolist(), model
    )

    scores = funding_embeddings @ project_embedding[0]

    results["score"] = np.clip(scores, 0, 1) * 100

    return results.sort_values(
        "score",
        ascending=False,
        kind="stable"
    )
