"""CultPass MCP tools server for external database operations."""

import os
from datetime import datetime
from typing import Optional
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastmcp import FastMCP

# Import CultPass models
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from data.models import cultpass

# Initialize MCP server
mcp = FastMCP("CultPass Tools")

# Database setup
DB_PATH = os.path.join(os.path.dirname(__file__), '..', '..', 'data', 'external', 'cultpass.db')
engine = create_engine(f"sqlite:///{DB_PATH}", echo=False)
Session = sessionmaker(bind=engine)


def get_session():
    """Get database session."""
    return Session()


@mcp.tool()
def lookup_user(user_id: str) -> dict:
    """
    Retrieve user information by user ID.
    
    Args:
        user_id: CultPass user ID
        
    Returns:
        User information dictionary or error
        
    Example:
        >>> result = lookup_user("a4ab87")
        >>> print(result["full_name"])
        Alice Kingsley
    """
    try:
        session = get_session()
        user = session.query(cultpass.User).filter_by(user_id=user_id).first()
        session.close()
        
        if not user:
            return {
                "error": "User not found",
                "error_code": "NOT_FOUND"
            }
        
        return {
            "user_id": user.user_id,
            "full_name": user.full_name,
            "email": user.email,
            "is_blocked": user.is_blocked,
            "created_at": user.created_at.isoformat() if user.created_at else None
        }
    except Exception as e:
        return {
            "error": f"Database error: {str(e)}",
            "error_code": "DATABASE_ERROR"
        }


@mcp.tool()
def get_subscription(user_id: str) -> dict:
    """
    Get subscription details for a user.
    
    Args:
        user_id: CultPass user ID
        
    Returns:
        Subscription information dictionary or error
        
    Example:
        >>> result = get_subscription("a4ab87")
        >>> print(result["status"], result["tier"])
        cancelled basic
    """
    try:
        session = get_session()
        user = session.query(cultpass.User).filter_by(user_id=user_id).first()
        
        if not user:
            session.close()
            return {
                "error": "User not found",
                "error_code": "NOT_FOUND"
            }
        
        subscription = user.subscription
        session.close()
        
        if not subscription:
            return {
                "error": "No subscription found for user",
                "error_code": "NOT_FOUND"
            }
        
        return {
            "subscription_id": subscription.subscription_id,
            "user_id": subscription.user_id,
            "status": subscription.status,
            "tier": subscription.tier,
            "monthly_quota": subscription.monthly_quota,
            "started_at": subscription.started_at.isoformat() if subscription.started_at else None,
            "ended_at": subscription.ended_at.isoformat() if subscription.ended_at else None
        }
    except Exception as e:
        return {
            "error": f"Database error: {str(e)}",
            "error_code": "DATABASE_ERROR"
        }


@mcp.tool()
def cancel_subscription(user_id: str, reason: str) -> dict:
    """
    Cancel a user's subscription.
    
    Args:
        user_id: CultPass user ID
        reason: Cancellation reason
        
    Returns:
        Success status and details or error
        
    Example:
        >>> result = cancel_subscription("f556c0", "User requested cancellation")
        >>> print(result["success"])
        True
    """
    try:
        session = get_session()
        user = session.query(cultpass.User).filter_by(user_id=user_id).first()
        
        if not user:
            session.close()
            return {
                "error": "User not found",
                "error_code": "NOT_FOUND"
            }
        
        if user.is_blocked:
            session.close()
            return {
                "error": "Cannot cancel subscription for blocked user",
                "error_code": "PERMISSION_DENIED"
            }
        
        subscription = user.subscription
        
        if not subscription:
            session.close()
            return {
                "error": "No subscription found for user",
                "error_code": "NOT_FOUND"
            }
        
        if subscription.status == "cancelled":
            session.close()
            return {
                "error": "Subscription is already cancelled",
                "error_code": "INVALID_STATE"
            }
        
        # Cancel the subscription
        subscription.status = "cancelled"
        subscription.ended_at = datetime.now()
        session.commit()
        
        result = {
            "success": True,
            "message": f"Subscription cancelled successfully. Reason: {reason}",
            "subscription_id": subscription.subscription_id,
            "ended_at": subscription.ended_at.isoformat()
        }
        
        session.close()
        return result
        
    except Exception as e:
        return {
            "error": f"Database error: {str(e)}",
            "error_code": "DATABASE_ERROR"
        }


@mcp.tool()
def update_subscription_tier(user_id: str, new_tier: str) -> dict:
    """
    Upgrade or downgrade subscription tier.
    
    Args:
        user_id: CultPass user ID
        new_tier: New tier ("basic" or "premium")
        
    Returns:
        Success status and updated details or error
        
    Example:
        >>> result = update_subscription_tier("f556c0", "premium")
        >>> print(result["new_tier"], result["monthly_quota"])
        premium 8
    """
    if new_tier not in ["basic", "premium"]:
        return {
            "error": "Invalid tier. Must be 'basic' or 'premium'",
            "error_code": "VALIDATION_ERROR"
        }
    
    try:
        session = get_session()
        user = session.query(cultpass.User).filter_by(user_id=user_id).first()
        
        if not user:
            session.close()
            return {
                "error": "User not found",
                "error_code": "NOT_FOUND"
            }
        
        subscription = user.subscription
        
        if not subscription:
            session.close()
            return {
                "error": "No subscription found for user",
                "error_code": "NOT_FOUND"
            }
        
        if subscription.status == "cancelled":
            session.close()
            return {
                "error": "Cannot change tier on cancelled subscription",
                "error_code": "INVALID_STATE"
            }
        
        old_tier = subscription.tier
        
        # Update tier and quota
        subscription.tier = new_tier
        subscription.monthly_quota = 8 if new_tier == "premium" else 4
        session.commit()
        
        result = {
            "success": True,
            "message": f"Subscription tier updated from {old_tier} to {new_tier}",
            "old_tier": old_tier,
            "new_tier": new_tier,
            "monthly_quota": subscription.monthly_quota
        }
        
        session.close()
        return result
        
    except Exception as e:
        return {
            "error": f"Database error: {str(e)}",
            "error_code": "DATABASE_ERROR"
        }


@mcp.tool()
def get_reservations(user_id: str) -> dict:
    """
    List all reservations for a user.
    
    Args:
        user_id: CultPass user ID
        
    Returns:
        Dictionary with list of reservations or error
        
    Example:
        >>> result = get_reservations("a4ab87")
        >>> print(len(result["reservations"]))
        2
    """
    try:
        session = get_session()
        user = session.query(cultpass.User).filter_by(user_id=user_id).first()
        
        if not user:
            session.close()
            return {
                "error": "User not found",
                "error_code": "NOT_FOUND"
            }
        
        reservations_list = []
        for reservation in user.reservations:
            experience = reservation.experience
            reservations_list.append({
                "reservation_id": reservation.reservation_id,
                "experience_id": reservation.experience_id,
                "experience_title": experience.title if experience else "Unknown",
                "experience_location": experience.location if experience else "Unknown",
                "when": experience.when.isoformat() if experience and experience.when else None,
                "status": reservation.status
            })
        
        session.close()
        
        return {
            "reservations": reservations_list,
            "count": len(reservations_list)
        }
        
    except Exception as e:
        return {
            "error": f"Database error: {str(e)}",
            "error_code": "DATABASE_ERROR"
        }


@mcp.tool()
def cancel_reservation(reservation_id: str) -> dict:
    """
    Cancel a specific reservation.
    
    Args:
        reservation_id: Reservation ID to cancel
        
    Returns:
        Success status and details or error
        
    Example:
        >>> result = cancel_reservation("abc123")
        >>> print(result["success"], result["refund_quota"])
        True True
    """
    try:
        session = get_session()
        reservation = session.query(cultpass.Reservation).filter_by(
            reservation_id=reservation_id
        ).first()
        
        if not reservation:
            session.close()
            return {
                "error": "Reservation not found",
                "error_code": "NOT_FOUND"
            }
        
        if reservation.status == "cancelled":
            session.close()
            return {
                "error": "Reservation is already cancelled",
                "error_code": "INVALID_STATE"
            }
        
        # Cancel the reservation
        reservation.status = "cancelled"
        session.commit()
        
        result = {
            "success": True,
            "message": "Reservation cancelled successfully",
            "reservation_id": reservation.reservation_id,
            "refund_quota": True  # Quota slot is refunded
        }
        
        session.close()
        return result
        
    except Exception as e:
        return {
            "error": f"Database error: {str(e)}",
            "error_code": "DATABASE_ERROR"
        }


@mcp.tool()
def check_available_experiences() -> dict:
    """
    List all available experiences with slots.
    
    Returns:
        Dictionary with list of available experiences
        
    Example:
        >>> result = check_available_experiences()
        >>> print(len(result["experiences"]))
        7
    """
    try:
        session = get_session()
        experiences = session.query(cultpass.Experience).filter(
            cultpass.Experience.slots_available > 0
        ).all()
        
        experiences_list = []
        for exp in experiences:
            experiences_list.append({
                "experience_id": exp.experience_id,
                "title": exp.title,
                "description": exp.description,
                "location": exp.location,
                "when": exp.when.isoformat() if exp.when else None,
                "slots_available": exp.slots_available,
                "is_premium": exp.is_premium
            })
        
        session.close()
        
        return {
            "experiences": experiences_list,
            "count": len(experiences_list)
        }
        
    except Exception as e:
        return {
            "error": f"Database error: {str(e)}",
            "error_code": "DATABASE_ERROR"
        }


if __name__ == "__main__":
    # Run the MCP server
    mcp.run()


