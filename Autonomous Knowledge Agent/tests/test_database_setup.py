"""Tests for database setup and data population."""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from data.models import udahub


def test_knowledge_articles_count():
    """Test that knowledge base has at least 14 articles."""
    # Connect to the actual database that was set up
    db_path = "data/core/udahub.db"
    engine = create_engine(f"sqlite:///{db_path}", echo=False)
    Session = sessionmaker(bind=engine)
    session = Session()
    
    # Query knowledge articles
    articles = session.query(udahub.Knowledge).all()
    session.close()
    
    # Should have at least 14 articles
    assert len(articles) >= 14, f"Expected at least 14 articles, found {len(articles)}"


def test_knowledge_articles_categories():
    """Test that articles cover required categories."""
    db_path = "data/core/udahub.db"
    engine = create_engine(f"sqlite:///{db_path}", echo=False)
    Session = sessionmaker(bind=engine)
    session = Session()
    
    articles = session.query(udahub.Knowledge).all()
    session.close()
    
    # Check that we have diversity in tags
    all_tags = []
    for article in articles:
        if article.tags:
            all_tags.extend([tag.strip().lower() for tag in article.tags.split(',')])
    
    # Should have articles about different topics
    assert "billing" in all_tags or "refund" in all_tags, "Missing billing articles"
    assert "technical" in all_tags or "login" in all_tags, "Missing technical articles"
    assert "account" in all_tags or "profile" in all_tags, "Missing account articles"
    assert "experience" in all_tags or "reservation" in all_tags, "Missing experience articles"


def test_articles_have_content():
    """Test that all articles have title and content."""
    db_path = "data/core/udahub.db"
    engine = create_engine(f"sqlite:///{db_path}", echo=False)
    Session = sessionmaker(bind=engine)
    session = Session()
    
    articles = session.query(udahub.Knowledge).all()
    session.close()
    
    for article in articles:
        assert article.title, f"Article {article.article_id} missing title"
        assert article.content, f"Article {article.article_id} missing content"
        assert len(article.content) > 50, f"Article {article.article_id} content too short"


def test_database_models_exist():
    """Test that all required database models are defined."""
    # Check UDA-Hub models
    assert hasattr(udahub, 'Account')
    assert hasattr(udahub, 'User')
    assert hasattr(udahub, 'Ticket')
    assert hasattr(udahub, 'TicketMetadata')
    assert hasattr(udahub, 'TicketMessage')
    assert hasattr(udahub, 'Knowledge')


def test_account_exists():
    """Test that CultPass account exists in database."""
    db_path = "data/core/udahub.db"
    engine = create_engine(f"sqlite:///{db_path}", echo=False)
    Session = sessionmaker(bind=engine)
    session = Session()
    
    account = session.query(udahub.Account).filter_by(account_id="cultpass").first()
    session.close()
    
    assert account is not None, "CultPass account not found"
    assert account.account_name == "CultPass Card"


