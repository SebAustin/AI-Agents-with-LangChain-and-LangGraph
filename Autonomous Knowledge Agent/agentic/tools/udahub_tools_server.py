"""UDA-Hub MCP tools server for internal platform operations."""

import os
import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastmcp import FastMCP

# Import UDA-Hub models
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from data.models import udahub

# Initialize MCP server
mcp = FastMCP("UDA-Hub Tools")

# Database setup
DB_PATH = os.path.join(os.path.dirname(__file__), '..', '..', 'data', 'core', 'udahub.db')
engine = create_engine(f"sqlite:///{DB_PATH}", echo=False)
Session = sessionmaker(bind=engine)


def get_session():
    """Get database session."""
    return Session()


@mcp.tool()
def get_ticket_history(user_id: str, limit: int = 10) -> dict:
    """
    Retrieve past tickets for a user.
    
    Args:
        user_id: UDA-Hub internal user_id (not external_user_id)
        limit: Maximum number of tickets to return
        
    Returns:
        Dictionary with list of past tickets or error
        
    Example:
        >>> result = get_ticket_history("a104aa35-5f37-4230-b247-21d24961e526")
        >>> print(len(result["tickets"]))
        1
    """
    try:
        session = get_session()
        user = session.query(udahub.User).filter_by(user_id=user_id).first()
        
        if not user:
            session.close()
            return {
                "error": "User not found",
                "error_code": "NOT_FOUND"
            }
        
        tickets_list = []
        for ticket in user.tickets[:limit]:
            metadata = ticket.ticket_metadata
            message_count = len(ticket.messages)
            
            tickets_list.append({
                "ticket_id": ticket.ticket_id,
                "created_at": ticket.created_at.isoformat() if ticket.created_at else None,
                "status": metadata.status if metadata else "unknown",
                "main_issue_type": metadata.main_issue_type if metadata else None,
                "message_count": message_count,
                "resolved": metadata.status == "resolved" if metadata else False
            })
        
        session.close()
        
        return {
            "tickets": tickets_list,
            "count": len(tickets_list)
        }
        
    except Exception as e:
        return {
            "error": f"Database error: {str(e)}",
            "error_code": "DATABASE_ERROR"
        }


def _update_ticket_status_direct(ticket_id: str, status: str, main_issue_type: Optional[str] = None) -> dict:
    """Direct function for updating ticket status (not wrapped as MCP tool)."""
    try:
        session = get_session()
        ticket = session.query(udahub.Ticket).filter_by(ticket_id=ticket_id).first()
        
        if not ticket:
            session.close()
            return {
                "error": "Ticket not found",
                "error_code": "NOT_FOUND"
            }
        
        # Get or create ticket metadata
        metadata = ticket.ticket_metadata
        if not metadata:
            metadata = udahub.TicketMetadata(ticket_id=ticket_id)
            session.add(metadata)
        
        # Update status
        metadata.status = status
        if main_issue_type:
            metadata.main_issue_type = main_issue_type
        metadata.updated_at = datetime.utcnow()
        
        session.commit()
        session.close()
        
        return {
            "success": True,
            "ticket_id": ticket_id,
            "status": status,
            "main_issue_type": main_issue_type
        }
        
    except Exception as e:
        return {
            "error": f"Database error: {str(e)}",
            "error_code": "DATABASE_ERROR"
        }


@mcp.tool()
def update_ticket_status(ticket_id: str, status: str, main_issue_type: Optional[str] = None) -> dict:
    """
    Update ticket metadata status.
    
    Args:
        ticket_id: Ticket ID to update
        status: New status ("open", "in_progress", "resolved", "escalated")
        main_issue_type: Optional issue type classification
        
    Returns:
        Success status and updated details or error
        
    Example:
        >>> result = update_ticket_status("uuid-1234", "resolved", "billing")
        >>> print(result["success"], result["status"])
        True resolved
    """
    valid_statuses = ["open", "in_progress", "resolved", "escalated"]
    
    if status not in valid_statuses:
        return {
            "error": f"Invalid status. Must be one of: {', '.join(valid_statuses)}",
            "error_code": "VALIDATION_ERROR"
        }
    
    # Use the direct function
    return _update_ticket_status_direct(ticket_id, status, main_issue_type)


@mcp.tool()
def add_ticket_message(ticket_id: str, role: str, content: str) -> dict:
    """
    Add a message to a ticket conversation.
    
    Args:
        ticket_id: Ticket ID
        role: Message role ("user", "agent", "ai", "system")
        content: Message content
        
    Returns:
        Success status and message details or error
        
    Example:
        >>> result = add_ticket_message(
        ...     "uuid-1234",
        ...     "ai",
        ...     "I've cancelled your subscription as requested."
        ... )
        >>> print(result["success"])
        True
    """
    valid_roles = ["user", "agent", "ai", "system"]
    
    if role not in valid_roles:
        return {
            "error": f"Invalid role. Must be one of: {', '.join(valid_roles)}",
            "error_code": "VALIDATION_ERROR"
        }
    
    try:
        session = get_session()
        ticket = session.query(udahub.Ticket).filter_by(ticket_id=ticket_id).first()
        
        if not ticket:
            session.close()
            return {
                "error": "Ticket not found",
                "error_code": "NOT_FOUND"
            }
        
        # Create new message
        message = udahub.TicketMessage(
            message_id=str(uuid.uuid4()),
            ticket_id=ticket_id,
            role=udahub.RoleEnum[role],
            content=content
        )
        
        session.add(message)
        session.commit()
        
        result = {
            "success": True,
            "message_id": message.message_id,
            "ticket_id": ticket_id,
            "created_at": message.created_at.isoformat() if message.created_at else None
        }
        
        session.close()
        return result
        
    except Exception as e:
        return {
            "error": f"Database error: {str(e)}",
            "error_code": "DATABASE_ERROR"
        }


@mcp.tool()
def get_ticket_details(ticket_id: str) -> dict:
    """
    Get full details of a ticket including all messages.
    
    Args:
        ticket_id: Ticket ID
        
    Returns:
        Ticket details with all messages or error
        
    Example:
        >>> result = get_ticket_details("uuid-1234")
        >>> print(result["status"], len(result["messages"]))
        open 1
    """
    try:
        session = get_session()
        ticket = session.query(udahub.Ticket).filter_by(ticket_id=ticket_id).first()
        
        if not ticket:
            session.close()
            return {
                "error": "Ticket not found",
                "error_code": "NOT_FOUND"
            }
        
        metadata = ticket.ticket_metadata
        
        messages_list = []
        for message in ticket.messages:
            messages_list.append({
                "message_id": message.message_id,
                "role": message.role.name,
                "content": message.content,
                "created_at": message.created_at.isoformat() if message.created_at else None
            })
        
        result = {
            "ticket_id": ticket.ticket_id,
            "user_id": ticket.user_id,
            "account_id": ticket.account_id,
            "channel": ticket.channel,
            "created_at": ticket.created_at.isoformat() if ticket.created_at else None,
            "status": metadata.status if metadata else "unknown",
            "main_issue_type": metadata.main_issue_type if metadata else None,
            "tags": metadata.tags if metadata else None,
            "messages": messages_list
        }
        
        session.close()
        return result
        
    except Exception as e:
        return {
            "error": f"Database error: {str(e)}",
            "error_code": "DATABASE_ERROR"
        }


@mcp.tool()
def search_long_term_memory(query: str, user_id: Optional[str] = None, top_k: int = 3) -> dict:
    """
    Semantic search of past ticket resolutions.
    
    Note: This is a placeholder that returns empty results.
    The actual implementation requires integration with the long-term memory vector store.
    
    Args:
        query: Search query
        user_id: Optional user_id to filter results
        top_k: Number of results to return
        
    Returns:
        Dictionary with similar past tickets
        
    Example:
        >>> result = search_long_term_memory("can't log in to account", top_k=3)
        >>> print(len(result["similar_tickets"]))
        0
    """
    # Placeholder implementation
    # The actual implementation will be in the long_term_memory module
    return {
        "similar_tickets": [],
        "count": 0,
        "note": "Long-term memory search not yet implemented. Will be integrated with vector store."
    }


@mcp.tool()
def create_user_if_not_exists(account_id: str, external_user_id: str, user_name: str) -> dict:
    """
    Create a user record if it doesn't exist.
    
    Args:
        account_id: Account ID (e.g., "cultpass")
        external_user_id: External user ID from client system
        user_name: User's full name
        
    Returns:
        User details (existing or newly created)
        
    Example:
        >>> result = create_user_if_not_exists("cultpass", "f556c0", "Bob Stone")
        >>> print(result["user_id"])
        abc-123-def-456
    """
    try:
        session = get_session()
        
        # Check if user exists
        user = session.query(udahub.User).filter_by(
            account_id=account_id,
            external_user_id=external_user_id
        ).first()
        
        if user:
            session.close()
            return {
                "user_id": user.user_id,
                "account_id": user.account_id,
                "external_user_id": user.external_user_id,
                "user_name": user.user_name,
                "created": False
            }
        
        # Create new user
        new_user = udahub.User(
            user_id=str(uuid.uuid4()),
            account_id=account_id,
            external_user_id=external_user_id,
            user_name=user_name
        )
        
        session.add(new_user)
        session.commit()
        
        result = {
            "user_id": new_user.user_id,
            "account_id": new_user.account_id,
            "external_user_id": new_user.external_user_id,
            "user_name": new_user.user_name,
            "created": True
        }
        
        session.close()
        return result
        
    except Exception as e:
        return {
            "error": f"Database error: {str(e)}",
            "error_code": "DATABASE_ERROR"
        }


if __name__ == "__main__":
    # Run the MCP server
    mcp.run()


