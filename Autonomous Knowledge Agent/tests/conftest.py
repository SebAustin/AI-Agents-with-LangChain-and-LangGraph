"""Pytest configuration and shared fixtures for UDA-Hub tests."""

import os
import sys
import pytest
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))


@pytest.fixture
def sample_user():
    """Sample user data for testing."""
    return {
        "user_id": "test-user-123",
        "external_user_id": "f556c0",
        "full_name": "Test User",
        "email": "test@example.com",
        "is_blocked": False
    }


@pytest.fixture
def sample_ticket():
    """Sample ticket data for testing."""
    return {
        "ticket_id": "test-ticket-001",
        "account_id": "cultpass",
        "user_id": "test-user-123",
        "channel": "chat",
        "status": "open"
    }


@pytest.fixture
def sample_knowledge_article():
    """Sample knowledge base article for testing."""
    return {
        "article_id": "test-article-001",
        "title": "How to Cancel Subscription",
        "content": "To cancel your subscription, go to Settings > Subscription > Cancel.",
        "tags": "billing, cancellation"
    }


@pytest.fixture
def sample_classification():
    """Sample classification result for testing."""
    return {
        "ticket_type": "billing",
        "urgency": "medium",
        "user_intent": "Cancel subscription",
        "key_issues": ["cancellation", "billing"]
    }


@pytest.fixture
def sample_agent_state():
    """Sample agent state for testing."""
    from langchain_core.messages import HumanMessage
    
    return {
        "messages": [HumanMessage(content="I want to cancel my subscription")],
        "ticket_id": "test-ticket-001",
        "user_id": "test-user-123",
        "account_id": "cultpass",
        "external_user_id": "f556c0",
        "classification": {},
        "knowledge_results": [],
        "confidence": 0.0,
        "actions_taken": [],
        "next_agent": "",
        "supervisor_reasoning": "",
        "escalated": False,
        "escalation_reason": "",
        "escalation_summary": "",
        "resolved": False
    }


@pytest.fixture
def mock_vector_store(monkeypatch):
    """Mock vector store for testing without actual embeddings."""
    class MockVectorStore:
        def __init__(self, documents=None):
            self.documents = documents or []
        
        def similarity_search_with_score(self, query, k=5):
            # Return mock results
            from langchain_core.documents import Document
            doc = Document(
                page_content="Sample article content",
                metadata={
                    "article_id": "test-001",
                    "title": "Test Article",
                    "tags": "test"
                }
            )
            return [(doc, 0.2)]  # Low distance = high similarity
        
        def add_documents(self, documents):
            self.documents.extend(documents)
        
        def save_local(self, path):
            pass
    
    return MockVectorStore()


@pytest.fixture
def mock_llm_response(monkeypatch):
    """Mock LLM response for testing without API calls."""
    class MockLLM:
        def __init__(self, response_content="Mock response"):
            self.response_content = response_content
        
        def invoke(self, messages):
            from langchain_core.messages import AIMessage
            return AIMessage(content=self.response_content)
    
    return MockLLM


@pytest.fixture(autouse=True)
def set_test_env_vars(monkeypatch):
    """Set test environment variables."""
    # Set dummy OpenAI API key for tests that don't mock
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-key-for-testing")


# Test database paths
TEST_DB_DIR = os.path.join(os.path.dirname(__file__), 'test_data')


@pytest.fixture(scope="session", autouse=True)
def setup_test_databases():
    """Setup test databases before any tests run."""
    os.makedirs(TEST_DB_DIR, exist_ok=True)
    yield
    # Cleanup after all tests
    # Could remove test databases here if desired


@pytest.fixture
def test_cultpass_db_path():
    """Path to test CultPass database."""
    return os.path.join(TEST_DB_DIR, 'test_cultpass.db')


@pytest.fixture
def test_udahub_db_path():
    """Path to test UDA-Hub database."""
    return os.path.join(TEST_DB_DIR, 'test_udahub.db')


