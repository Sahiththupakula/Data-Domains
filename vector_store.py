"""
vector_store.py — Zvec wrapper for RFP embeddings.
Handles collection creation, embedding, insertion, and querying.
"""

import os
from typing import List
import zvec
from sentence_transformers import SentenceTransformer
from rich.console import Console

console = Console()

# MiniLM produces 384-dimensional vectors — fast, accurate, free
EMBEDDING_DIM = 384
MODEL_NAME = "all-MiniLM-L6-v2"

# Lazy-load model once per process (expensive to reload)
_model: SentenceTransformer | None = None


def _get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        console.print("[dim]  → Loading embedding model (first run may download ~90MB)...[/dim]")
        _model = SentenceTransformer(MODEL_NAME)
    return _model


def embed_texts(texts: List[str]) -> List[List[float]]:
    """Convert a list of text strings to 384-dim float vectors."""
    model = _get_model()
    embeddings = model.encode(texts, show_progress_bar=False, normalize_embeddings=True)
    return embeddings.tolist()


def create_collection(store_dir: str, collection_name: str) -> zvec.Collection:
    """
    Create (or open if exists) a Zvec collection for a given RFP.
    Each RFP gets its own subdirectory inside store_dir.
    """
    coll_path = os.path.join(store_dir, collection_name)
    schema = zvec.CollectionSchema(
        name=collection_name,
        vectors=zvec.VectorSchema("embedding", zvec.DataType.VECTOR_FP32, EMBEDDING_DIM),
    )
    if os.path.exists(coll_path):
        collection = zvec.open(coll_path)
    else:
        collection = zvec.create_and_open(path=coll_path, schema=schema)
    return collection


def insert_chunks(collection: zvec.Collection, chunks: List[str]):
    """Embed and insert all text chunks into the Zvec collection."""
    if not chunks:
        return
    console.print(f"[dim]  → Embedding {len(chunks)} chunks...[/dim]")
    vectors = embed_texts(chunks)
    for i, (chunk, vector) in enumerate(zip(chunks, vectors)):
        doc = zvec.Doc(
            id=str(i),
            vectors={"embedding": vector},
            payload={"text": chunk, "chunk_index": i},
        )
        collection.insert(doc)
    console.print(f"[dim]  → Inserted {len(chunks)} vectors into Zvec[/dim]")


def query_collection(collection: zvec.Collection, question: str, top_k: int = 5) -> List[str]:
    """
    Retrieve the top_k most relevant chunks for a given question.
    Returns a list of text strings.
    """
    question_vector = embed_texts([question])[0]
    results = collection.query(
        vectors=zvec.VectorQuery("embedding", vector=question_vector),
        topk=top_k,
    )
    texts = []
    for result in results:
        payload = result.payload if hasattr(result, "payload") else {}
        if isinstance(payload, dict) and "text" in payload:
            texts.append(payload["text"])
    return texts
