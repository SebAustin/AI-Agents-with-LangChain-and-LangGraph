"""RAG (Retrieval-Augmented Generation) module for knowledge base search."""

from .vector_store import (
    initialize_vector_store,
    load_vector_store,
    save_vector_store,
    search_knowledge,
    calculate_confidence,
    enhance_query,
)

__all__ = [
    "initialize_vector_store",
    "load_vector_store",
    "save_vector_store",
    "search_knowledge",
    "calculate_confidence",
    "enhance_query",
]


