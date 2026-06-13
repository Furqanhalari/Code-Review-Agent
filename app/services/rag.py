from pathlib import Path

import chromadb
from chromadb.utils import embedding_functions

from app.config import KNOWLEDGE_DIR

_chroma_client: chromadb.ClientAPI | None = None
_collection = None


def _get_collection():
    """
    Load markdown review guidance into a local Chroma collection.

    At review time we retrieve relevant snippets so the LLM follows a
    consistent checklist (bugs, security, performance, maintainability).
    """
    global _chroma_client, _collection
    if _collection is not None:
        return _collection

    _chroma_client = chromadb.PersistentClient(path=str(KNOWLEDGE_DIR / ".chroma"))
    embed_fn = embedding_functions.DefaultEmbeddingFunction()
    _collection = _chroma_client.get_or_create_collection(
        name="review_knowledge",
        embedding_function=embed_fn,
        metadata={"hnsw:space": "cosine"},
    )

    if _collection.count() == 0:
        _seed_knowledge_docs(_collection)

    return _collection


def _seed_knowledge_docs(collection) -> None:
    docs: list[str] = []
    ids: list[str] = []
    metadatas: list[dict] = []

    for path in sorted(KNOWLEDGE_DIR.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        chunks = _chunk_markdown(text, max_chars=800)
        for index, chunk in enumerate(chunks):
            doc_id = f"{path.stem}-{index}"
            docs.append(chunk)
            ids.append(doc_id)
            metadatas.append({"source": path.name, "chunk": index})

    if docs:
        collection.add(documents=docs, ids=ids, metadatas=metadatas)


def _chunk_markdown(text: str, max_chars: int = 800) -> list[str]:
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks: list[str] = []
    current = ""

    for paragraph in paragraphs:
        if len(current) + len(paragraph) + 2 <= max_chars:
            current = f"{current}\n\n{paragraph}".strip()
        else:
            if current:
                chunks.append(current)
            current = paragraph

    if current:
        chunks.append(current)

    return chunks or [text[:max_chars]]


def retrieve_review_guidance(diff_excerpt: str, top_k: int = 4) -> str:
    """Retrieve the most relevant review checklist snippets for a diff."""
    collection = _get_collection()
    query = diff_excerpt[:2000] if diff_excerpt else "code review checklist"
    results = collection.query(query_texts=[query], n_results=top_k)

    documents = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]

    if not documents:
        return "No additional review guidance retrieved."

    lines = ["Relevant review checklist guidance:"]
    for doc, meta in zip(documents, metadatas):
        source = meta.get("source", "unknown") if meta else "unknown"
        lines.append(f"\n--- From {source} ---\n{doc}")

    return "\n".join(lines)
