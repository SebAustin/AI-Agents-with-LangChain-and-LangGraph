"""Tests for RAG (Retrieval-Augmented Generation) functionality."""

import pytest
from agentic.rag import vector_store as vs


def test_initialize_vector_store():
    """Test vector store initialization with sample articles."""
    articles = [
        {
            "article_id": "1",
            "title": "How to Cancel",
            "content": "To cancel your subscription, go to Settings",
            "tags": "billing"
        },
        {
            "article_id": "2",
            "title": "Login Help",
            "content": "If you can't log in, reset your password",
            "tags": "technical"
        }
    ]
    
    vector_store = vs.initialize_vector_store(articles)
    assert vector_store is not None


def test_calculate_confidence():
    """Test confidence calculation."""
    # High confidence scenario
    results_high = [
        {"relevance_score": 0.9},
        {"relevance_score": 0.85},
        {"relevance_score": 0.8}
    ]
    confidence = vs.calculate_confidence(results_high, top_k=5)
    assert confidence >= 0.6, "High relevance should give decent confidence"
    
    # Low confidence scenario
    results_low = [
        {"relevance_score": 0.5}
    ]
    confidence = vs.calculate_confidence(results_low, top_k=5)
    assert confidence < 0.7, "Low relevance should give low confidence"
    
    # No results
    confidence = vs.calculate_confidence([], top_k=5)
    assert confidence == 0.0, "No results should give zero confidence"


def test_enhance_query():
    """Test query enhancement with metadata."""
    query = "I can't access my account"
    
    # Without metadata
    enhanced = vs.enhance_query(query)
    assert enhanced == query
    
    # With metadata
    metadata = {
        "ticket_type": "technical",
        "urgency": "high"
    }
    enhanced = vs.enhance_query(query, metadata)
    assert "[technical]" in enhanced
    assert "(urgent)" in enhanced


def test_search_knowledge_with_mock(mock_vector_store):
    """Test knowledge search with mock vector store."""
    # Mock search returns sample results
    results = mock_vector_store.similarity_search_with_score("test query", k=3)
    
    assert len(results) > 0
    assert all(isinstance(r, tuple) for r in results)


def test_confidence_thresholds():
    """Test that confidence scoring aligns with thresholds."""
    # Very high confidence
    high_results = [
        {"relevance_score": 0.95},
        {"relevance_score": 0.92},
        {"relevance_score": 0.90},
        {"relevance_score": 0.88},
        {"relevance_score": 0.85}
    ]
    high_conf = vs.calculate_confidence(high_results, top_k=5)
    assert high_conf >= 0.9, "Should be very high confidence"
    
    # Borderline confidence
    med_results = [
        {"relevance_score": 0.75},
        {"relevance_score": 0.72}
    ]
    med_conf = vs.calculate_confidence(med_results, top_k=5)
    assert 0.5 <= med_conf <= 0.8, "Should be medium confidence"


